# AI Index Contract

The AI index is the routing contract, not a duplicate knowledge base.

Runtime use of the `hope-knowledge` skill must enter through the DingTalk 《AI索引知识库》. Treat that DingTalk space as the only AI index entry for company knowledge routing.

The skill must not maintain a second copy of source boundaries, source priority or business routing logic. The AI index, in turn, must not be the source of truth for CLI versions, concrete command syntax or adapter response fields.

Resolve conflicts by ownership:

- The published AI index wins for source selection, business routing, bounded retrieval scope, security level and permission rules.
- Runtime capability discovery wins for the current `dws`, `hws` or other adapter commands, flags and machine-readable response contract.
- Treat command examples embedded in an older AI index as non-normative. Do not execute an obsolete command merely because it remains in a published index page.

Expected documents or sections in the DingTalk AI index:

- `README.md`: human-readable entry map.
- `01-知识源目录.md`: registered knowledge sources.
- `02-检索路由.md`: intent-to-source routing.
- `03-术语别名.md`: query expansion terms.
- `04-权限边界.md`: permission and access boundaries.
- `05-内部资源导航.md`: internal system entry points, demo environments, and registered internal adapters such as HopeSkills.
- `06-产品版本索引.md`: product version routing index generated from product directories and titles.
- `sources/<source>/`: detailed source-specific indexes when published.

Each source entry should include:

- `name`
- `securityLevel`
- `accessType`
- `workspaceId`, URL, or adapter-specific locator when available
- permission or fallback rule

Routing entries should include:

- intent or topic
- representative keywords
- selected source
- adapter
- permission note when relevant
- required logical operation when relevant, without binding a CLI version or concrete command spelling

Reading the DingTalk AI index is a routing-control action. It is not a DingTalk business-content recall branch and does not count toward the number of recalled sources.

Source selection is performed by `hope-knowledge`, not by a multi-source flag in the AI index:

- Explicit HWS, `hnc`, Nextcloud, contextually unambiguous `NC`, private-knowledge or access-request wording selects the HWS private branch only.
- Explicit DWS, DingTalk, DingTalk knowledge-base or DingTalk-document wording selects the DWS business-content branch only.
- A general company-knowledge request without explicit source keywords uses the default `DWS + HWS` dual recall.
- Dedicated `llms`, `api`, `index`, `skill` and `mcp` routes remain exclusive and do not automatically add HWS.
- Multi-source means that the runtime actually selected and queried more than one registered source from the index. The index does not maintain a `multiSource`, `primarySource` or equivalent flag.

The registered Nextcloud private-knowledge source must declare `securityLevel=L2`, `accessType=cli`, the HWS adapter locator, permission rules, and the need for document recall, catalog recall, readable-original and access-request capabilities. `hnc` is the current Nextcloud command group under HWS, not a separate adapter. Exact commands, Provider field names and error codes belong to the HWS runtime contract. A web files URL is a human navigation link, not the machine retrieval contract.

The current source set is whatever the published AI index declares. Do not infer support from examples in the skill, old package contents, local generated files, or memory.

If the AI index provides a bounded retrieval method, such as a workspace-limited `dws doc search`, a source-specific directory index, an `llms.txt`, or a structured API, follow that method first. Global enterprise search is only an auxiliary recall method when the AI index explicitly permits it or when no bounded source is available.
