# Skills shortlist for Gemini discussion (2026-12-22)

Kings Shop static prototype (AR/EN, 1,308 products, bot checkout). We audited
GitHub skills for professional, human (not AI-looking) design/frontend/
security/SEO/accessibility. Concepts adapted locally in
`custom-skills/kings-shop-web-craft`; nothing bulk-installed, no upstream
code copied. Gemini: rank which to apply first, challenge overlaps, suggest
anything better for an Egyptian Arabic digital-goods store.

| Skill | Source | License | Stars/activity (search evidence) | Use for us |
|---|---|---|---|---|
| impeccable | pbakaus/impeccable | Apache-2.0 | ~110k stars, active | anti-generic-AI-UI critique/polish/audit |
| taste-skill | Leonxlnx/taste-skill | MIT | ~116-132k, active | art direction, reference-first, browser check |
| frontend-design | anthropics/skills | Apache-2.0 | ~195-208k repo | already installed locally |
| frontend-ui-engineering + security-and-hardening | addyosmani/agent-skills | MIT | ~118-126k, updated days ago | WCAG/responsive + hardening |
| modern-web-guidance | GoogleChrome/modern-web-guidance | Apache-2.0 / CC-BY-4.0 guides | ~30.9k, updated Dec 14 | modern platform, CWV, a11y |
| web-design-guidelines | vercel-labs/agent-skills | MIT in README, no LICENSE file | ~30-36k repo | pre-ship UI audit gate (concepts only) |
| humanizer | blader/humanizer | MIT | widely forked v2.5.1+ | de-AI copy, Egyptian voice |
| CheatSheetSeries | OWASP/CheatSheetSeries | CC-BY-SA-4.0 | flagship, updated Dec 20 | security reference only |
| claude-seo | AgriciDaniel/claude-seo | MIT | v2.6.3 | SEO audit structure, defer heavy install |
| ui-ux-pro-max | nextlevelbuilder/ui-ux-pro-max-skill | MIT | ~150-166k | design-system lookup, optional |

Rejected/deferred: bulk packs (50-61 skills, low stars, unclear provenance),
skills needing API keys/paid services, React/Next-specific packs (site is
static vanilla), any no-license repo for vendoring.

Questions for Gemini:
1. Which 3 give most conversion lift for Egyptian students/gamers/designers?
2. Arabic RTL typography/layout pitfalls the English-first skills miss?
3. Trust signals without fake scarcity for manual-delivery digital goods?
4. SEO structure for 1,308 products on static hosting without thin pages?
