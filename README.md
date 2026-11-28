# agent-idempotency

A 75-line demo of why AI agents place duplicate orders, and the fix.

An agent calls a tool. The tool calls an API. The API saves the order, but the reply times out.
The agent retries. Now there are two orders.

```
python3 demo.py
```

```
1) No idempotency key
    attempt 1: timed out, retrying
    orders created: 2  <-- duplicate!

2) New key on every retry (looks right, is not)
    attempt 1: timed out, retrying
    orders created: 2  <-- duplicate!

3) One key per intent, reused on retry
    attempt 1: timed out, retrying
    orders created: 1  OK
```

## The rules

1. **Make the key once per intent**, before the first attempt. Reuse it on every retry.
2. **The server saves key -> response.** Same key again? Return the saved response. Do not do the work twice.
3. **Same key, different request? Reject it.** That is a bug in the caller, not a retry.
4. **Save the key in the same transaction as the write.** Otherwise a crash between them brings the duplicate back.
5. **Expire old keys** (24 hours is common).

## Files

- `demo.py`: fake order API + agent tool with retries, three runs.
- `test_demo.py`: `python3 -m unittest test_demo`

Write-up: [Your AI Agent Just Ordered Twice](https://medium.com/@nigamkartikey0212/your-ai-agent-just-ordered-twice-d37898466146)

MIT licence. By [Kartikey Nigam](https://kartikey-nigam.github.io).
