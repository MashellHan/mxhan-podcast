<!--
Keep one focused, atomic outcome per PR.
-->

## Summary
-

## Why
-

## Verification
- [ ] `.venv/bin/python -m unittest discover -s tests -v` passed
- [ ] Local security & lint checks passed (`ruff`, `bandit`, secret hygiene)
- [ ] Rendered page verified in browser (if UI/site changed)

## Security & Scope Checklist
- [ ] Single responsibility (no bundled unrelated changes)
- [ ] No secrets, tokens, or local credentials committed
- [ ] No unescaped user/source HTML interpolation or `shell=True` subprocess calls
- [ ] Linked issue (`Closes #...`) if fixing a reported bug/finding
