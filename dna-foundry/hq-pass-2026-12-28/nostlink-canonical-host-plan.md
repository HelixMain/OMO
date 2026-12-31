# NostLink canonical host plan — 2026-12-28

Internal plan. Not a publish, not a DNS write, not a domain purchase, not a Cloudflare change.

Owner decision: the product name is NostLink. Demo stage uses DuckDNS. A real domain comes after clients. That later move is a migration note, not the current host.

CARD question Q-001 is still the open one-line description (`identity.one_line_description`, `identity.business_category`). Its `owner_answer` stays null. This host plan does not answer Q-001.

`domain_purchase_status` on the canonical card stays `parked`. Door `D-002.destination` stays null.

`DIRECTORY_HOST` in `dna-foundry/site-staging/static/directory-host.js` is `nostlink-directory.duckdns.org`. Staging `og:url` is built from that host plus the page path. No DuckDNS token is stored. The token placeholder, if an updater is added later, is the name `DUCKDNS_TOKEN_PENDING` with no value.

Checked 2026-12-28 with `dig` (A) and `getent hosts`: all six names returned NXDOMAIN and no A or AAAA answer. A name that does not resolve is not proof DuckDNS will let us claim it. No account was created and no name was claimed.

## Demo hosts

| Component | Old name or host still in use | Demo host now |
| --- | --- | --- |
| Landing | `helixmain.duckdns.org`, and the unpurchased name `helixmain.com` | `nostlink.duckdns.org` |
| Directory | `dashboard.iadooh.duckdns.org` | `nostlink-directory.duckdns.org` |
| Card | public card page on the landing host (`/card.html`) | `nostlink-card.duckdns.org` |
| Mesh | `mesh.iadooh.duckdns.org` | `nostlink-mesh.duckdns.org` |
| Caller | `caller.helixmain.duckdns.org`, `caller.iadooh.duckdns.org` | `nostlink-caller.duckdns.org` |
| Voice | `voice.helixmain.duckdns.org`, `voice.iadooh.duckdns.org` | `nostlink-voice.duckdns.org` |

Hugo `baseURL` in the repo is `https://nostlink.duckdns.org/`. The site is not published. The contact link uses `hello@nostlink.duckdns.org` and is not a configured mailbox.

The caller page in the repo points at `nostlink-caller.duckdns.org`, `nostlink-card.duckdns.org`, and `nostlink-voice.duckdns.org`. Those names do not resolve yet. The live caller directory outside this repo was not copied and the voice service was not restarted.

The mesh docs keep `https://mesh.iadooh.duckdns.org/qr/mesh-voice.png` as the URL that is serving today, and name `https://nostlink-mesh.duckdns.org/qr/mesh-voice.png` as the planned canonical host.

## What the owner does to claim the names

Create or open a DuckDNS account, add each of the six subdomains, and point each one at the demo host. The machine that serves the current mesh QR is Contabo `vmi3841448`, public address `173.249.19.47`. That address is the existing demo machine, not a new DNS change made here. Do not put the DuckDNS token in the repo.

## Left in place on purpose

- `/opt/helixmain` and `/var/www/helixmain-site` are disk paths for the running tree. They were not renamed.
- `HELIX_*` environment names are the running API contract, including the cross-repo harness. They were not renamed.
- `github.com/HelixMain/...` is an external git org. It was not renamed.
- Passkeys stay bound to `dashboard.iadooh.duckdns.org` until an owner-approved cutover. Changing the relying-party id breaks existing passkeys.
- Nginx `server_name` for `helixmain.duckdns.org` stays, because the repo copy is a byte copy of the live site file. It was not edited and not deployed.
- The `site.publish` tool string still names `https://helixmain.duckdns.org/b/{companyId}/` because that is the URL the current publisher returns. Docs now also name the planned host `https://nostlink.duckdns.org/b/{companyId}/`.
- Several OMO docs are read-only for this seat. They still say to buy `helixmain.com` or they still name the old hosts. Those lines were not changed. Nothing was purchased.
- Evidence logs and checklist notes that record what a host returned on a date were not rewritten.
