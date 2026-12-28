// Projecthoney Desktop - RFC 6455 WebSocket Unit Tests
// MIT License - Copyright (c) 2026 ARX

package ws

import (
	"bufio"
	"bytes"
	"encoding/binary"
	"io"
	"net"
	"net/http"
	"net/http/httptest"
	"strings"
	"sync"
	"testing"
	"time"
)

func writeClientFrame(t *testing.T, w io.Writer, fin bool, opcode byte, payload []byte) {
	t.Helper()
	var b0 byte = opcode & 0x0F
	if fin {
		b0 |= 0x80
	}
	hdr := []byte{b0}
	n := len(payload)
	switch {
	case n <= 125:
		hdr = append(hdr, 0x80|byte(n))
	case n <= 65535:
		var ext [2]byte
		binary.BigEndian.PutUint16(ext[:], uint16(n))
		hdr = append(hdr, 0x80|126, ext[0], ext[1])
	default:
		var ext [8]byte
		binary.BigEndian.PutUint64(ext[:], uint64(n))
		hdr = append(hdr, append([]byte{0x80 | 127}, ext[:]...)...)
	}
	mask := [4]byte{0x37, 0xFA, 0x21, 0x3D}
	hdr = append(hdr, mask[:]...)
	masked := make([]byte, n)
	for i := range payload {
		masked[i] = payload[i] ^ mask[i&3]
	}
	if _, err := w.Write(hdr); err != nil {
		t.Fatalf("write frame header: %v", err)
	}
	if n > 0 {
		if _, err := w.Write(masked); err != nil {
			t.Fatalf("write frame payload: %v", err)
		}
	}
}

func readServerFrame(t *testing.T, r io.Reader) (opcode byte, payload []byte) {
	t.Helper()
	var hdr [2]byte
	if _, err := io.ReadFull(r, hdr[:]); err != nil {
		t.Fatalf("read server frame hdr: %v", err)
	}
	opcode = hdr[0] & 0x0F
	if hdr[1]&0x80 != 0 {
		t.Fatalf("server frame must not be masked")
	}
	length := int64(hdr[1] & 0x7F)
	switch length {
	case 126:
		var ext [2]byte
		if _, err := io.ReadFull(r, ext[:]); err != nil {
			t.Fatalf("read ext16: %v", err)
		}
		length = int64(binary.BigEndian.Uint16(ext[:]))
	case 127:
		var ext [8]byte
		if _, err := io.ReadFull(r, ext[:]); err != nil {
			t.Fatalf("read ext64: %v", err)
		}
		length = int64(binary.BigEndian.Uint64(ext[:]))
	}
	payload = make([]byte, int(length))
	if length > 0 {
		if _, err := io.ReadFull(r, payload); err != nil {
			t.Fatalf("read server payload: %v", err)
		}
	}
	return opcode, payload
}

func TestComputeAcceptKeyRFC6455Vector(t *testing.T) {
	// Official RFC 6455 Section 1.3 vector.
	got := ComputeAcceptKey("dGhlIHNhbXBsZSBub25jZQ==")
	want := "s3pPLMBiTxaQ9kYGzzhZRbK+xOo="
	if got != want {
		t.Fatalf("ComputeAcceptKey = %q, want %q", got, want)
	}
}

func TestWSUpgradeFragmentationPingPongAndLargePayloads(t *testing.T) {
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		conn, err := Upgrade(w, r)
		if err != nil {
			return
		}
		defer conn.Close(CloseNormal, "bye")
		for {
			op, msg, err := conn.ReadMessage()
			if err != nil {
				return
			}
			if op == OpText {
				if err := conn.WriteText(msg); err != nil {
					return
				}
			}
		}
	}))
	defer srv.Close()

	addr := strings.TrimPrefix(srv.URL, "http://")
	tcp, err := net.DialTimeout("tcp", addr, 2*time.Second)
	if err != nil {
		t.Fatalf("dial server: %v", err)
	}
	defer tcp.Close()
	_ = tcp.SetDeadline(time.Now().Add(5 * time.Second))

	req := "GET /ws HTTP/1.1\r\n" +
		"Host: " + addr + "\r\n" +
		"Upgrade: websocket\r\n" +
		"Connection: Upgrade\r\n" +
		"Sec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==\r\n" +
		"Sec-WebSocket-Version: 13\r\n\r\n"
	if _, err := io.WriteString(tcp, req); err != nil {
		t.Fatalf("write upgrade req: %v", err)
	}

	br := bufio.NewReader(tcp)
	statusLine, err := br.ReadString('\n')
	if err != nil || !strings.Contains(statusLine, "101 Switching Protocols") {
		t.Fatalf("bad upgrade response line: %q err=%v", statusLine, err)
	}
	var gotAccept string
	for {
		line, err := br.ReadString('\n')
		if err != nil {
			t.Fatalf("read header: %v", err)
		}
		if line == "\r\n" {
			break
		}
		if strings.HasPrefix(strings.ToLower(line), "sec-websocket-accept:") {
			gotAccept = strings.TrimSpace(strings.SplitN(line, ":", 2)[1])
		}
	}
	if gotAccept != "s3pPLMBiTxaQ9kYGzzhZRbK+xOo=" {
		t.Fatalf("bad Sec-WebSocket-Accept: %q", gotAccept)
	}

	// 1) Fragmented text frame with interleaved Ping.
	writeClientFrame(t, tcp, false, OpText, []byte("hello "))
	writeClientFrame(t, tcp, true, OpPing, []byte("keepalive"))
	writeClientFrame(t, tcp, true, OpContinuation, []byte("projecthoney"))

	op, body := readServerFrame(t, br)
	if op != OpPong || string(body) != "keepalive" {
		t.Fatalf("expected pong keepalive, got op=%d body=%q", op, string(body))
	}
	op, body = readServerFrame(t, br)
	if op != OpText || string(body) != "hello projecthoney" {
		t.Fatalf("expected echoed fragmented message, got op=%d body=%q", op, string(body))
	}

	// 2) Extended 16-bit payload (> 125 bytes).
	med := bytes.Repeat([]byte("A"), 512)
	writeClientFrame(t, tcp, true, OpText, med)
	op, body = readServerFrame(t, br)
	if op != OpText || !bytes.Equal(body, med) {
		t.Fatalf("16-bit echo mismatch: op=%d len=%d", op, len(body))
	}

	// 3) Extended 64-bit payload (> 65535 bytes).
	big := bytes.Repeat([]byte("Z"), 70000)
	writeClientFrame(t, tcp, true, OpText, big)
	op, body = readServerFrame(t, br)
	if op != OpText || !bytes.Equal(body, big) {
		t.Fatalf("64-bit echo mismatch: op=%d len=%d", op, len(body))
	}

	// 4) Clean Close handshake.
	closePayload := []byte{0x03, 0xE8}
	writeClientFrame(t, tcp, true, OpClose, closePayload)
	op, _ = readServerFrame(t, br)
	if op != OpClose {
		t.Fatalf("expected Close frame reply, got op=%d", op)
	}
}

func TestWSConcurrentWritesAndBadVersionRejected(t *testing.T) {
	rec := httptest.NewRecorder()
	req := httptest.NewRequest(http.MethodGet, "/ws", nil)
	req.Header.Set("Connection", "Upgrade")
	req.Header.Set("Upgrade", "websocket")
	req.Header.Set("Sec-WebSocket-Version", "12")
	req.Header.Set("Sec-WebSocket-Key", "abc")
	if _, err := Upgrade(rec, req); err == nil {
		t.Fatalf("expected bad Sec-WebSocket-Version to fail")
	}

	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		conn, err := Upgrade(w, r)
		if err != nil {
			return
		}
		defer conn.Close(CloseNormal, "")
		var wg sync.WaitGroup
		for i := 0; i < 8; i++ {
			wg.Add(1)
			go func() {
				defer wg.Done()
				for j := 0; j < 5; j++ {
					_ = conn.WriteText([]byte("tick"))
				}
			}()
		}
		wg.Wait()
	}))
	defer srv.Close()

	addr := strings.TrimPrefix(srv.URL, "http://")
	tcp, err := net.DialTimeout("tcp", addr, 2*time.Second)
	if err != nil {
		t.Fatalf("dial: %v", err)
	}
	defer tcp.Close()
	_ = tcp.SetDeadline(time.Now().Add(3 * time.Second))
	_, _ = io.WriteString(tcp, "GET /ws HTTP/1.1\r\nHost: "+addr+"\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==\r\nSec-WebSocket-Version: 13\r\n\r\n")
	br := bufio.NewReader(tcp)
	for {
		line, err := br.ReadString('\n')
		if err != nil || line == "\r\n" {
			break
		}
	}
	count := 0
	for count < 40 {
		op, payload := readServerFrame(t, br)
		if op == OpText && string(payload) == "tick" {
			count++
		} else {
			break
		}
	}
	if count != 40 {
		t.Fatalf("expected 40 uncorrupted concurrent frames, got %d", count)
	}
}
