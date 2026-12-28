// Projecthoney Desktop - Pure Stdlib RFC 6455 WebSocket Server
// MIT License - Copyright (c) 2026 ARX

package ws

import (
	"bufio"
	"crypto/sha1"
	"encoding/base64"
	"encoding/binary"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net"
	"net/http"
	"strings"
	"sync"
	"time"
)

const (
	wsGUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"

	OpContinuation = 0x0
	OpText         = 0x1
	OpBinary       = 0x2
	OpClose        = 0x8
	OpPing         = 0x9
	OpPong         = 0xA

	CloseNormal           uint16 = 1000
	CloseProtocolError    uint16 = 1002
	CloseMessageTooBig    uint16 = 1009
	DefaultMaxMessageSize int64  = 4 * 1024 * 1024
)

// ErrClosed indicates a write or read occurred on a closed WebSocket connection.
var ErrClosed = errors.New("websocket connection closed")

// Conn represents a single hijacked RFC 6455 server-side WebSocket connection.
type Conn struct {
	netConn        net.Conn
	br             *bufio.Reader
	maxMessageSize int64

	readMu    sync.Mutex
	writeMu   sync.Mutex
	stateMu   sync.Mutex
	closed    bool
	closeSent bool
}

func headerContainsToken(values []string, token string) bool {
	want := strings.ToLower(token)
	for _, v := range values {
		for _, part := range strings.Split(v, ",") {
			if strings.ToLower(strings.TrimSpace(part)) == want {
				return true
			}
		}
	}
	return false
}

// ComputeAcceptKey returns the RFC 6455 Sec-WebSocket-Accept response header value.
func ComputeAcceptKey(clientKey string) string {
	h := sha1.New()
	_, _ = io.WriteString(h, strings.TrimSpace(clientKey))
	_, _ = io.WriteString(h, wsGUID)
	return base64.StdEncoding.EncodeToString(h.Sum(nil))
}

// Upgrade validates the HTTP WebSocket handshake, hijacks the TCP socket, and sends 101 Switching Protocols.
func Upgrade(w http.ResponseWriter, r *http.Request) (*Conn, error) {
	if r.Method != http.MethodGet {
		http.Error(w, "method not allowed", http.StatusMethodNotAllowed)
		return nil, fmt.Errorf("websocket upgrade requires GET, got %s", r.Method)
	}
	if !headerContainsToken(r.Header.Values("Connection"), "upgrade") ||
		!headerContainsToken(r.Header.Values("Upgrade"), "websocket") {
		http.Error(w, "upgrade required", http.StatusUpgradeRequired)
		return nil, errors.New("missing websocket upgrade headers")
	}
	if strings.TrimSpace(r.Header.Get("Sec-WebSocket-Version")) != "13" {
		w.Header().Set("Sec-WebSocket-Version", "13")
		http.Error(w, "unsupported websocket version", http.StatusBadRequest)
		return nil, errors.New("unsupported Sec-WebSocket-Version")
	}
	key := strings.TrimSpace(r.Header.Get("Sec-WebSocket-Key"))
	if key == "" {
		http.Error(w, "missing Sec-WebSocket-Key", http.StatusBadRequest)
		return nil, errors.New("missing Sec-WebSocket-Key")
	}

	hijacker, ok := w.(http.Hijacker)
	if !ok {
		http.Error(w, "hijacking not supported", http.StatusInternalServerError)
		return nil, errors.New("http.ResponseWriter does not support hijacking")
	}
	netConn, brw, err := hijacker.Hijack()
	if err != nil {
		return nil, fmt.Errorf("hijack connection: %w", err)
	}

	accept := ComputeAcceptKey(key)
	resp := "HTTP/1.1 101 Switching Protocols\r\n" +
		"Upgrade: websocket\r\n" +
		"Connection: Upgrade\r\n" +
		"Sec-WebSocket-Accept: " + accept + "\r\n\r\n"
	if _, err := brw.WriteString(resp); err != nil {
		_ = netConn.Close()
		return nil, fmt.Errorf("write upgrade response: %w", err)
	}
	if err := brw.Flush(); err != nil {
		_ = netConn.Close()
		return nil, fmt.Errorf("flush upgrade response: %w", err)
	}

	return &Conn{
		netConn:        netConn,
		br:             brw.Reader,
		maxMessageSize: DefaultMaxMessageSize,
	}, nil
}

// SetMaxMessageSize overrides the maximum accepted frame/message size in bytes.
func (c *Conn) SetMaxMessageSize(limit int64) {
	if limit > 0 {
		c.maxMessageSize = limit
	}
}

// SetReadDeadline sets the underlying socket read deadline.
func (c *Conn) SetReadDeadline(t time.Time) error {
	return c.netConn.SetReadDeadline(t)
}

// SetWriteDeadline sets the underlying socket write deadline.
func (c *Conn) SetWriteDeadline(t time.Time) error {
	return c.netConn.SetWriteDeadline(t)
}

// ReadMessage reads the next complete text or binary message, transparently handling
// fragmentation, client unmasking, ping/pong keepalives, and close frames.
func (c *Conn) ReadMessage() (int, []byte, error) {
	c.readMu.Lock()
	defer c.readMu.Unlock()

	var (
		fragOpcode int
		fragBuf    []byte
		inFrag     bool
	)

	for {
		opcode, fin, payload, err := c.readFrame()
		if err != nil {
			return 0, nil, err
		}

		switch opcode {
		case OpPing:
			_ = c.writeControl(OpPong, payload)
			continue
		case OpPong:
			continue
		case OpClose:
			code := CloseNormal
			if len(payload) >= 2 {
				code = binary.BigEndian.Uint16(payload[:2])
			}
			_ = c.Close(code, "")
			return OpClose, nil, io.EOF
		case OpContinuation:
			if !inFrag {
				_ = c.Close(CloseProtocolError, "unexpected continuation frame")
				return 0, nil, errors.New("unexpected continuation frame")
			}
			if int64(len(fragBuf))+int64(len(payload)) > c.maxMessageSize {
				_ = c.Close(CloseMessageTooBig, "message exceeds limit")
				return 0, nil, errors.New("fragmented message too large")
			}
			fragBuf = append(fragBuf, payload...)
			if fin {
				return fragOpcode, fragBuf, nil
			}
		case OpText, OpBinary:
			if inFrag {
				_ = c.Close(CloseProtocolError, "interleaved data frame")
				return 0, nil, errors.New("interleaved data frame during fragmentation")
			}
			if fin {
				return opcode, payload, nil
			}
			inFrag = true
			fragOpcode = opcode
			fragBuf = append(fragBuf[:0], payload...)
		default:
			_ = c.Close(CloseProtocolError, "unsupported opcode")
			return 0, nil, fmt.Errorf("unsupported websocket opcode %d", opcode)
		}
	}
}

func (c *Conn) readFrame() (opcode int, fin bool, payload []byte, err error) {
	var hdr [2]byte
	if _, err := io.ReadFull(c.br, hdr[:]); err != nil {
		return 0, false, nil, err
	}
	fin = (hdr[0] & 0x80) != 0
	rsv := hdr[0] & 0x70
	if rsv != 0 {
		_ = c.Close(CloseProtocolError, "nonzero RSV bits")
		return 0, false, nil, errors.New("nonzero RSV bits without negotiated extension")
	}
	opcode = int(hdr[0] & 0x0F)
	masked := (hdr[1] & 0x80) != 0
	length := int64(hdr[1] & 0x7F)

	isControl := opcode >= 0x8
	if isControl && (!fin || length > 125) {
		_ = c.Close(CloseProtocolError, "invalid control frame")
		return 0, false, nil, errors.New("invalid websocket control frame")
	}
	if !masked {
		_ = c.Close(CloseProtocolError, "client frame must be masked")
		return 0, false, nil, errors.New("unmasked client websocket frame")
	}

	switch length {
	case 126:
		var ext [2]byte
		if _, err := io.ReadFull(c.br, ext[:]); err != nil {
			return 0, false, nil, err
		}
		length = int64(binary.BigEndian.Uint16(ext[:]))
	case 127:
		var ext [8]byte
		if _, err := io.ReadFull(c.br, ext[:]); err != nil {
			return 0, false, nil, err
		}
		rawLen := binary.BigEndian.Uint64(ext[:])
		if rawLen > uint64(c.maxMessageSize) {
			_ = c.Close(CloseMessageTooBig, "frame exceeds limit")
			return 0, false, nil, errors.New("websocket frame too large")
		}
		length = int64(rawLen)
	}

	if length > c.maxMessageSize {
		_ = c.Close(CloseMessageTooBig, "frame exceeds limit")
		return 0, false, nil, errors.New("websocket frame too large")
	}

	var maskKey [4]byte
	if _, err := io.ReadFull(c.br, maskKey[:]); err != nil {
		return 0, false, nil, err
	}

	if length == 0 {
		return opcode, fin, []byte{}, nil
	}
	payload = make([]byte, int(length))
	if _, err := io.ReadFull(c.br, payload); err != nil {
		return 0, false, nil, err
	}
	for i := range payload {
		payload[i] ^= maskKey[i&3]
	}
	return opcode, fin, payload, nil
}

// WriteText sends an unmasked RFC 6455 text frame.
func (c *Conn) WriteText(data []byte) error {
	return c.writeFrame(OpText, data)
}

// WriteBinary sends an unmasked RFC 6455 binary frame.
func (c *Conn) WriteBinary(data []byte) error {
	return c.writeFrame(OpBinary, data)
}

// WriteJSON marshals v as JSON and writes it as a text frame.
func (c *Conn) WriteJSON(v any) error {
	data, err := json.Marshal(v)
	if err != nil {
		return err
	}
	return c.WriteText(data)
}

// WritePing sends an RFC 6455 ping control frame.
func (c *Conn) WritePing(data []byte) error {
	if len(data) > 125 {
		data = data[:125]
	}
	return c.writeControl(OpPing, data)
}

func (c *Conn) writeControl(opcode byte, payload []byte) error {
	if len(payload) > 125 {
		payload = payload[:125]
	}
	return c.writeFrame(opcode, payload)
}

func (c *Conn) writeFrame(opcode byte, payload []byte) error {
	c.writeMu.Lock()
	defer c.writeMu.Unlock()

	c.stateMu.Lock()
	closed := c.closed
	c.stateMu.Unlock()
	if closed {
		return ErrClosed
	}

	var hdr [10]byte
	hdrLen := 2
	hdr[0] = 0x80 | (opcode & 0x0F)
	n := len(payload)
	switch {
	case n <= 125:
		hdr[1] = byte(n)
	case n <= 65535:
		hdr[1] = 126
		binary.BigEndian.PutUint16(hdr[2:4], uint16(n))
		hdrLen = 4
	default:
		hdr[1] = 127
		binary.BigEndian.PutUint64(hdr[2:10], uint64(n))
		hdrLen = 10
	}

	if err := c.netConn.SetWriteDeadline(time.Now().Add(5 * time.Second)); err != nil {
		return err
	}
	if _, err := c.netConn.Write(hdr[:hdrLen]); err != nil {
		return err
	}
	if n > 0 {
		if _, err := c.netConn.Write(payload); err != nil {
			return err
		}
	}
	return nil
}

// Close sends a close frame (at most once) and closes the underlying TCP socket.
func (c *Conn) Close(code uint16, reason string) error {
	c.stateMu.Lock()
	if c.closed {
		c.stateMu.Unlock()
		return nil
	}
	sendClose := !c.closeSent
	c.closeSent = true
	c.closed = true
	c.stateMu.Unlock()

	if sendClose {
		if len(reason) > 123 {
			reason = reason[:123]
		}
		buf := make([]byte, 2+len(reason))
		binary.BigEndian.PutUint16(buf[:2], code)
		copy(buf[2:], reason)

		c.writeMu.Lock()
		_ = c.netConn.SetWriteDeadline(time.Now().Add(500 * time.Millisecond))
		hdr := [2]byte{0x80 | OpClose, byte(len(buf))}
		_, _ = c.netConn.Write(hdr[:])
		_, _ = c.netConn.Write(buf)
		c.writeMu.Unlock()
	}
	return c.netConn.Close()
}
