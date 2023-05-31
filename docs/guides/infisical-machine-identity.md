# Infisical machine identity

Lets a tool on a machine, like Claude Code, read secrets from Infisical without a browser login.
It uses Universal Auth, a client id and a client secret that belong to a machine identity, not to a person.

## Check

It logs in and prints only whether a token came back, never the values.

```bash
set -a; . ~/.config/infisical/claude.env; set +a
curl -s -X POST https://infisical.iardo.live/api/v1/auth/universal-auth/login \
  -H 'Content-Type: application/json' \
  -d "{\"clientId\":\"$INFISICAL_UNIVERSAL_AUTH_CLIENT_ID\",\"clientSecret\":\"$INFISICAL_UNIVERSAL_AUTH_CLIENT_SECRET\"}" \
  | python3 -c 'import sys,json; print("ok" if json.load(sys.stdin).get("accessToken") else "failed")'
```

## Files

| File                             | Used by                            | Holds                                               |
|----------------------------------|------------------------------------|-----------------------------------------------------|
| `~/.config/infisical/claude.env` | Claude Code, through `llm-secrets` | The client id and the client secret of the identity |

The setup seeds it empty from `config/app/infisical` when it is missing, and never overwrites it.
The values are filled in by hand on each machine and never go in the repo.

## Reading

1. Log in with `POST /api/v1/auth/universal-auth/login`, it returns an access token.
2. List the projects the identity can see with `GET /api/v1/projects`.
3. Read the secrets with `GET /api/v4/secrets?projectId=<id>&environment=live&secretPath=%2F`.

The production environment is `live`, not `prod`.

## Setup

### File

Done on each machine.

```bash
mkdir -p ~/.config/infisical
nvim ~/.config/infisical/claude.env
chmod 600 ~/.config/infisical/claude.env
```

Inside, it looks like this, with the values of the identity after each `=`.

```
# Machine identity of Universal Auth, fill in the values only in the copy of the machine.
INFISICAL_UNIVERSAL_AUTH_CLIENT_ID=
INFISICAL_UNIVERSAL_AUTH_CLIENT_SECRET=
```

- Never paste the values in a chat, a commit or a command argument.
- The mode must be `600`, so only the user reads it.

### Identity

Done once in the Infisical web app, the identity is shared by every machine.

1. Open `Organization Settings`, then `Access Control`, then `Machine Identities`, and create one.
   - Give it the organization role `No Access`, the project role in step 4 is what lets it read.
   - Name it after its use, like `claude`.
2. Open the identity, go to `Authentication` and add `Universal Auth`.
   - Copy the `Client ID`.
   - Leave the access token settings as they are, or lower the time to live.
3. In `Client Secrets` create a secret.
   - Copy it right away, Infisical shows it only once.
4. Open each project the identity must read, go to `Access Control`, then `Machine Identities`, and add it.
   - Use the role `Viewer`, read only.

A new client secret can be created at any time, and the old one revoked from the same screen.

## Troubleshooting

| Symptom                    | Cause and fix                                                          |
|----------------------------|------------------------------------------------------------------------|
| Login works, no projects   | The identity was not added to the project, or has no role in it        |
| The check prints `failed`  | Wrong client id or secret, or the secret was revoked, create a new one |
| The file is world readable | Run `chmod 600 ~/.config/infisical/claude.env`                         |
| The secrets list is empty  | Wrong environment or path, the environment is `live` and the path `/`  |
