"""Lua scripts backing RateLimiter.

The check-and-record runs as a single atomic EVAL. A pipeline cannot do this:
its commands interleave with other clients, so N racing requests all ZADD before
any ZCARD sees them and every one slips through. Running the whole decision in
one script serialises it on the Redis side, which is the only place the count is
authoritative. Keys are passed via KEYS (naming stays in rate_limiter), the
window/limit via ARGV (no constants).
"""

# KEYS: request log key (sorted set of timestamps)
# ARGV: now_ms, window_ms, limit, member (unique per request)
# Returns: 1 if the request is rate-limited (rejected), 0 if allowed.
# Order matters: evict expired entries first so the count reflects only the live
# window, then check-then-add so a rejected request is never recorded -- it must
# not inflate the window or keep the key alive past the caller's traffic.
SLIDING_WINDOW = """
local key = KEYS[1]
local now = tonumber(ARGV[1])
local window = tonumber(ARGV[2])
local limit = tonumber(ARGV[3])
local member = ARGV[4]

redis.call('ZREMRANGEBYSCORE', key, '-inf', now - window)

if redis.call('ZCARD', key) >= limit then
    return 1
end

redis.call('ZADD', key, now, member)
redis.call('PEXPIRE', key, window)
return 0
"""
