"""Redis operations for issuing and redeeming paired login credentials."""

# KEYS: account challenge, token lookup. ARGV: email, code digest, password digest, TTL.
ISSUE_CHALLENGE = """
local previous = redis.call('GET', KEYS[1])
if previous then
    redis.call('DEL', cjson.decode(previous).token_key)
end

local data = {
    token_key = KEYS[2],
    code_hash = ARGV[2],
    credential = ARGV[3],
}
redis.call('SET', KEYS[1], cjson.encode(data), 'EX', ARGV[4])
redis.call('SET', KEYS[2], ARGV[1], 'EX', ARGV[4])
"""

INVALIDATE_CHALLENGE = """
local current = redis.call('GET', KEYS[1])
if current then
    redis.call('DEL', cjson.decode(current).token_key, KEYS[1])
end
"""

# Runs before CREATE_SESSION in the same script. Errors return before any
# session is created. A successful claim falls through to session creation.
# KEYS[3:5]: account challenge, token lookup, account failure counter.
# ARGV[6:9]: code digest, password digest, attempt limit, failure window.
CLAIM_CHALLENGE = """
local raw = redis.call('GET', KEYS[3])
if not raw or redis.call('EXISTS', KEYS[4]) == 0 then
    return -1
end

local challenge = cjson.decode(raw)
if challenge.token_key ~= KEYS[4] or challenge.credential ~= ARGV[7] then
    return -1
end

local failures = tonumber(redis.call('GET', KEYS[5]) or '0')
if failures >= tonumber(ARGV[8]) then
    return -2
end

if challenge.code_hash ~= ARGV[6] then
    if redis.call('INCR', KEYS[5]) == 1 then
        redis.call('EXPIRE', KEYS[5], ARGV[9])
    end
    return -2
end

redis.call('DEL', KEYS[3], KEYS[4], KEYS[5])
"""


# Preserve the account-wide attempt budget when issuing a replacement code.
ISSUE_EMAIL_CHANGE_CODE = """
local previous = redis.call('GET', KEYS[1])
if previous and string.sub(previous, 1, 64) == ARGV[1] then
    return 0
end
redis.call('SET', KEYS[1], ARGV[1] .. ARGV[2], 'EX', 300)
return 1
"""
