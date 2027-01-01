# DNA book renderer (deterministic, 2027-01-01)
CARD -> public book.html + private client-book.html, stamped from book-template.html.
Reuses tenant_identity (npub/palette/doors, fail-closed) + templates/book.md spec.
Pipeline stage: run after CARD compile.
  python3 book_renderer.py --slug <slug> --card <card.json> --claims <claims.json> --out <staging-dir>
Public book customer-facing only; private book stays off public webroot.
Null price renders no price. Missing tenant/name or npub mismatch fails the build.
