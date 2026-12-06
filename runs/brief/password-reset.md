### Password reset with a one-time link

The token is the only secret in the flow. Store its hash, expire it in minutes, delete it on use, and answer the same way whether or not the email exists.

![Password reset with a one-time link](password-reset.svg)

<details><summary>Mermaid version</summary>

```mermaid
sequenceDiagram
    autonumber
    participant user as User
    participant web as Web app
    participant api as Auth API
    participant db as Users DB
    participant mail as Email service
    Note over user,mail: Request
    user->>api: POST /reset
    api->>db: store hash(token)
    api-)mail: send link
    Note over user,mail: Reset
    user->>web: open link
    web->>api: POST /reset/confirm
    api->>db: check + delete token
    api-xweb: 410 expired
    api->>db: new hash, end sessions
```

</details>


**Request**

1. **User → Auth API** `POST /reset`: Same answer whether or not the email exists, so accounts cannot be enumerated.
2. **Auth API → Users DB** `store hash(token)`: Random token, stored only as a hash, expires in 15 minutes.
3. **Auth API → Email service** `send link`: The link carries the raw token. It is never logged.

**Reset**

4. **User → Web app** `open link`: The user follows the link from the email.
5. **Web app → Auth API** `POST /reset/confirm`: Token plus new password.
6. **Auth API → Users DB** `check + delete token`: One query: match hash, check expiry, delete. A second use finds nothing.
7. **Auth API → Web app** `410 expired`: Expired or reused tokens stop here.
8. **Auth API → Users DB** `new hash, end sessions`: Existing sessions are revoked, so a stolen session cookie stops working too.

<sub>from a brief, not verified against code</sub>
