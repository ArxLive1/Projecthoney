// Projecthoney Desktop - Shorthand Numeric Amount Parser
// MIT License - Copyright (c) 2026 ARX

package config

import (
	"fmt"
	"math/big"
	"strings"
)

// MinAutoBuyTreatsAmount and MaxAutoBuyTreatsAmount bound Auto-Buy Treats quantities (up to 1,000T / 1Qa).
const (
	MinAutoBuyTreatsAmount int64 = 1
	MaxAutoBuyTreatsAmount int64 = 1_000_000_000_000_000
)

var shorthandMultipliers = map[string]int64{
	"":            1,
	"k":           1_000,
	"thousand":    1_000,
	"m":           1_000_000,
	"mil":         1_000_000,
	"million":     1_000_000,
	"b":           1_000_000_000,
	"bil":         1_000_000_000,
	"billion":     1_000_000_000,
	"t":           1_000_000_000_000,
	"tril":        1_000_000_000_000,
	"trillion":    1_000_000_000_000,
	"qa":          1_000_000_000_000_000,
	"q":           1_000_000_000_000_000,
	"quad":        1_000_000_000_000_000,
	"quadrillion": 1_000_000_000_000_000,
}

// ParseShorthandAmount parses exact integer quantities such as "1T", "1.25M",
// "25,000", or "2.5e12" in [MinAutoBuyTreatsAmount, MaxAutoBuyTreatsAmount].
func ParseShorthandAmount(raw string) (int64, error) {
	return ParseShorthandAmountRange(raw, MinAutoBuyTreatsAmount, MaxAutoBuyTreatsAmount)
}

// ParseShorthandAmountRange parses an exact positive integer shorthand amount within [minVal, maxVal].
func ParseShorthandAmountRange(raw string, minVal, maxVal int64) (int64, error) {
	s := strings.TrimSpace(raw)
	if s == "" {
		return 0, fmt.Errorf("amount must not be empty")
	}
	if strings.HasPrefix(s, "-") {
		return 0, fmt.Errorf("amount must be positive, got %q", raw)
	}
	if strings.HasPrefix(s, "+") {
		s = strings.TrimSpace(s[1:])
	}
	if s == "" {
		return 0, fmt.Errorf("amount must not be empty")
	}

	// Reject malformed comma grouping like "1,2" or trailing separators.
	if strings.Contains(s, ",") {
		numCandidate := s
		for i, r := range s {
			if (r >= 'a' && r <= 'z') || (r >= 'A' && r <= 'Z') {
				numCandidate = strings.TrimSpace(s[:i])
				break
			}
		}
		parts := strings.Split(numCandidate, ",")
		if len(parts[0]) < 1 || len(parts[0]) > 3 {
			return 0, fmt.Errorf("invalid comma grouping in %q", raw)
		}
		for _, p := range parts[1:] {
			if len(p) != 3 || !allDigits(p) {
				return 0, fmt.Errorf("invalid comma grouping in %q", raw)
			}
		}
		if !allDigits(parts[0]) {
			return 0, fmt.Errorf("invalid comma grouping in %q", raw)
		}
	}

	cleaned := strings.ReplaceAll(strings.ReplaceAll(s, ",", ""), "_", "")

	// Split numeric prefix from optional unit suffix, keeping scientific notation (e.g. 1e12).
	numEnd := 0
	seenDot := false
	seenExp := false
	seenDigit := false
	for numEnd < len(cleaned) {
		ch := cleaned[numEnd]
		switch {
		case ch >= '0' && ch <= '9':
			seenDigit = true
			numEnd++
		case ch == '.' && !seenDot && !seenExp:
			seenDot = true
			numEnd++
		case (ch == 'e' || ch == 'E') && seenDigit && !seenExp:
			// Treat as exponent only if followed by optional sign and digit.
			j := numEnd + 1
			if j < len(cleaned) && (cleaned[j] == '+' || cleaned[j] == '-') {
				j++
			}
			if j < len(cleaned) && cleaned[j] >= '0' && cleaned[j] <= '9' {
				seenExp = true
				numEnd = j + 1
				continue
			}
			// Otherwise break so suffix parser handles it (e.g. invalid suffix).
			goto splitDone
		default:
			goto splitDone
		}
	}
splitDone:
	if !seenDigit {
		return 0, fmt.Errorf("invalid numeric amount %q", raw)
	}
	numPart := cleaned[:numEnd]
	suffix := strings.ToLower(strings.TrimSpace(cleaned[numEnd:]))

	mult, ok := shorthandMultipliers[suffix]
	if !ok {
		return 0, fmt.Errorf("unsupported amount suffix %q in %q", suffix, raw)
	}

	rat, ok := new(big.Rat).SetString(numPart)
	if !ok {
		return 0, fmt.Errorf("invalid numeric amount %q", raw)
	}
	rat.Mul(rat, new(big.Rat).SetInt64(mult))
	if !rat.IsInt() {
		return 0, fmt.Errorf("amount must resolve to a whole number, got %q", raw)
	}
	valBig := rat.Num()
	if valBig.Cmp(big.NewInt(minVal)) < 0 || valBig.Cmp(big.NewInt(maxVal)) > 0 {
		return 0, fmt.Errorf("amount %s out of range [%d, %d]", valBig.String(), minVal, maxVal)
	}
	return valBig.Int64(), nil
}

func allDigits(s string) bool {
	if s == "" {
		return false
	}
	for i := 0; i < len(s); i++ {
		if s[i] < '0' || s[i] > '9' {
			return false
		}
	}
	return true
}
