# Architecture Overview — Identity, RBAC, and Audit Log

## Identity and Token Lifecycle
- **Users Table (users)**: Stores UUID primary keys, unique username, ull_name, ole enum (VIEWER, ENGINEER, ADMIN), rgon2 password_hash, is_active, created_at, and last_login_at.
- **Password Policy**: Enforces a minimum password length of 12 characters prior to hashing with rgon2-cffi.
- **JWT Claims**: Access tokens are signed with JWT_SECRET_KEY and include sub (user UUID), ole, exp (derived from JWT_ACCESS_TOKEN_EXPIRE_MINUTES), and jti (unique UUID per token).
- **Login Rate Limiting**: LoginRateLimiter tracks recent failed login timestamps in memory per username and per client IP across LOGIN_RATE_LIMIT_WINDOW_SECONDS and locks once LOGIN_RATE_LIMIT_MAX_ATTEMPTS is reached.

## Role-Based Access Control (RBAC)
- Role rank hierarchy: ADMIN (3) > ENGINEER (2) > VIEWER (1).
- equire_role(*roles) resolves the current active user from the bearer token and compares role rank against the minimum allowed role.
- Requests failing the role check emit an ACCESS_DENIED event in udit_logs and return HTTP 403 Forbidden.

## Three-Tier Audit Log Immutability
1. **Application Tier**: ppend_audit_log serializes chain head state (SELECT ... FOR UPDATE), strips sensitive secret keys so passwords and tokens are never logged, computes entry_hash = sha256(prev_hash + canonical_json), and provides no update or delete operations.
2. **Database Tier**: Migration 20261207_0001_init_users_and_audit_logs.py attaches 	rg_audit_logs_no_update_delete (BEFORE UPDATE OR DELETE ON audit_logs) calling prevent_audit_log_mutation() to raise an exception on any row mutation.
3. **Cryptographic Verification Tier**: erify_audit_chain walks udit_logs in id order starting from 64 zero bytes (GENESIS_HASH), verifying both prev_hash linkage and recomputed entry_hash values via GET /api/v1/audit/verify.
