## Summary

<!-- Briefly describe what this pull request changes and why. -->

## Type of Change

- [ ] Bug fix
- [ ] Feature / enhancement
- [ ] Documentation / beginner guide improvement
- [ ] CI / build workflow

## Verification Checklist

- [ ] `go -C desktop/go test -race ./...` passes (if touching Go code)
- [ ] `pytest desktop/tests/ -v` passes (if touching desktop vision or IPC)
- [ ] `pytest tests/ -v` passes (including `tests/test_security.py` secret/email scan)
- [ ] Zero secrets, `.env` files, personal emails, or Roblox cookies included
- [ ] ARX credits & MIT License preserved
