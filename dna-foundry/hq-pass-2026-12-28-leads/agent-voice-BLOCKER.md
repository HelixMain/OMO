# Lead Agent-Voice repo blockers

Checked (UTC): 2026-12-28T16:18:48Z
Agent: Lead Agent-Voice (`agent-356409c7-4b55-445a-b219-695ca79641b9`)

Status: ACL block cleared. Owner granted `openbot` access; all three repos are now readable, writable, and executable. No repo is still blocked at this access check.

| Repo | Mode/owner | read | write | exec | ACL evidence |
|---|---|---|---|---|---|
| `/opt/helixmain/repos/agent-voice` | `drwxrwx--- root:root` | yes | yes | yes | `user:openbot:rwx`, `user:muse:rwx`, `mask::rwx` |
| `/opt/helixmain/repos/mesh-voice` | `drwxrwx--- root:root` | yes | yes | yes | `user:openbot:rwx`, `user:muse:rwx`, `mask::rwx` |
| `/opt/helixmain/repos/Agent-Mesh` | `drwxrwx--- root:root` | yes | yes | yes | `user:openbot:rwx`, `user:muse:rwx`, `mask::rwx` |

Earlier blocker detail (2026-12-28T14:12:58Z) showed `agent-voice` as `0770 root:root` with ACL only for `muse`, and `mesh-voice`/`Agent-Mesh` as `0700 root:root` with no `openbot` entry. That state is superseded by the 16:18:48Z check above.
