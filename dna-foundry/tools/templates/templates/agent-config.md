# Agent config template
Builder: agent-voice tenant_config.build_tenant_config(card). One shape: voice, greeting (CARD name locked), tone, languages, hours, escalation, specialist_routes, capabilities, tools.
Every value from tenant CARD/agent block. Unknown tenant -> None (fail closed). Null escalation -> take message, NEVER owner/NostLink number. Tools declared only when capability on.
