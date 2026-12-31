# CARD template
Schema: card-protocol/schema/business-card.schema.json (business-card/0.1+). Generator: dna-extractor.
Required: identity.name/category, offerings (price null allowed, never invented), doors.identity.{npub,pubkey_hex,relay} from minted identity, doors.{main,book,caller,phone_page,mesh_page} with OWN npub.
Fail build if npub missing/shared. Draft=untrusted; owner-confirm bumps version+hash chain. Public/private layers: public card.json carries no proof.reviews/private scorecard.
