"""Lua scripts backing TwoFactorCodes.

Verification runs as a single atomic EVAL. Read-compare-decrement-write cannot be
split into separate round-trips: two requests racing with the same guessed code
would both GET the same attempts_left, both compare, and both write back the same
decremented value -- so the attempts counter is charged once for N tries and the
brute-force guard is bypassed. Running the whole decision in one script serialises
it on the Redis side, where the counter is authoritative. Keys are passed via KEYS
(naming stays in code.py), the submitted hash via ARGV.
"""

# KEYS: 2fa code key ("2fa:{user_id}")
# ARGV: SHA-256 hash of the user-submitted code
# Returns a two-element array {status, attempts_left}:
#   { 1, 0 } -- success: submitted hash matched; key deleted (one-time use).
#   { 0, n } -- wrong code, n (>0) attempts remaining; value rewritten KEEPTTL.
#   {-1, 0 } -- wrong code, attempts now exhausted; key deleted.
#   {-2, 0 } -- no code stored (key missing, already consumed, or expired).
# KEEPTTL preserves the original expiry set at creation, so a failed attempt never
# extends the code's lifetime.
VERIFY_2FA_CODE = """
local raw = redis.call('GET', KEYS[1])
if not raw then
    return {-2, 0}
end

local data = cjson.decode(raw)

if data.code_hash == ARGV[1] then
    redis.call('DEL', KEYS[1])
    return {1, 0}
end

local attempts_left = data.attempts_left - 1
if attempts_left <= 0 then
    redis.call('DEL', KEYS[1])
    return {-1, 0}
end

data.attempts_left = attempts_left
redis.call('SET', KEYS[1], cjson.encode(data), 'KEEPTTL')
return {0, attempts_left}
"""
