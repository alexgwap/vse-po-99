"""Lua scripts backing SessionStore.

Each mutation runs as a single atomic EVAL so the session key and the per-user
index can never drift out of sync under concurrent writers. Keys are passed in
via KEYS (naming stays in session_store), config values via ARGV (no constants).
"""

# KEYS: session key, user index key
# ARGV: session_id, ttl, now, max_sessions, session_data
# Returns: evicted session_ids (TTL-expired + count-evicted).
# Order matters: TTL cleanup -> count eviction -> write -> refresh index TTL, so
# overflow is counted against the cleaned set and the new session (written last)
# can never be its own victim.
CREATE_SESSION = """
local sid_key = KEYS[1]
local uid_key = KEYS[2]
local session_id = ARGV[1]
local ttl = tonumber(ARGV[2])
local now = tonumber(ARGV[3])
local max_sessions = tonumber(ARGV[4])
local session_data = ARGV[5]

-- Derive the session-key prefix from the full key, so naming isn't hardcoded here.
local prefix = string.sub(sid_key, 1, #sid_key - #session_id)
local evicted = {}

local expired = redis.call('ZRANGEBYSCORE', uid_key, '-inf', now - ttl)
for _, member in ipairs(expired) do
    redis.call('DEL', prefix .. member)
    evicted[#evicted + 1] = member
end
redis.call('ZREMRANGEBYSCORE', uid_key, '-inf', now - ttl)

local overflow = redis.call('ZCARD', uid_key) + 1 - max_sessions
if overflow > 0 then
    local victims = redis.call('ZRANGE', uid_key, 0, overflow - 1)
    for _, member in ipairs(victims) do
        redis.call('DEL', prefix .. member)
        evicted[#evicted + 1] = member
    end
    redis.call('ZREMRANGEBYRANK', uid_key, 0, overflow - 1)
end

redis.call('SET', sid_key, session_data, 'EX', ttl)
redis.call('ZADD', uid_key, now, session_id)
redis.call('EXPIRE', uid_key, ttl)

return evicted
"""

# KEYS: session key, user index key
# ARGV: session_id, ttl, now
# Returns: 1 if refreshed, 0 if the session no longer exists (stale index entry
# is dropped in that case, so a session can't be resurrected after expiry).
TOUCH_SESSION = """
local sid_key = KEYS[1]
local uid_key = KEYS[2]
local session_id = ARGV[1]
local ttl = tonumber(ARGV[2])
local now = tonumber(ARGV[3])

if redis.call('EXISTS', sid_key) == 0 then
    redis.call('ZREM', uid_key, session_id)
    return 0
end

redis.call('EXPIRE', sid_key, ttl)
redis.call('ZADD', uid_key, now, session_id)
redis.call('EXPIRE', uid_key, ttl)
return 1
"""

# KEYS: session key, user index key
# ARGV: session_id
# Returns: 1 if the session key existed (and was deleted), else 0.
DELETE_SESSION = """
local existed = redis.call('DEL', KEYS[1])
redis.call('ZREM', KEYS[2], ARGV[1])
return existed
"""

# KEYS: user index key
# ARGV: session-key prefix, session_id to keep ("" keeps none -> delete all)
# Returns: deleted session_ids. Redis drops the index key once it is emptied.
DELETE_SESSIONS = """
local uid_key = KEYS[1]
local prefix = ARGV[1]
local keep = ARGV[2]

local deleted = {}
local members = redis.call('ZRANGE', uid_key, 0, -1)
for _, member in ipairs(members) do
    if member ~= keep then
        redis.call('DEL', prefix .. member)
        redis.call('ZREM', uid_key, member)
        deleted[#deleted + 1] = member
    end
end
return deleted
"""
