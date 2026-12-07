# GitPulse UI Redesign Pass

This build keeps the existing FastAPI/API contracts and GitPulse workflows intact while upgrading the frontend presentation.

## Main visual changes

- GitHub-inspired dark surface system (`#0D1117`, `#161B22`, `#30363D`) with GitPulse blue/purple pulse accents.
- Larger, more readable typography across dashboard, panels, repository pages and workbench views.
- Rebuilt dashboard hero with a branded animated repository-intelligence pulse diagram.
- Rebuilt analyzer with clearer target guidance and a horizontal live analysis pipeline.
- New real-data dashboard overview cards using recorded activity and runtime status.
- Workflow rows replaced by asymmetric tool cards with clearer hierarchy.
- Softer panel treatment and fewer visually heavy nested borders.
- Repository header, metrics, health indicator, tabs and graph surfaces upgraded.
- Code Chat / Review workbench typography increased for readability.
- Responsive behavior retained for tablet/mobile widths.
- Reduced-motion preference still disables animation-heavy behavior through the existing setting.

## Validation performed

- `npm run typecheck` passes.
- Tailwind/CSS compilation passes.
- Full Next.js production compilation could not be completed in the Linux validation container because the uploaded dependency folder contains the Windows SWC binary and network access is unavailable for downloading the Linux SWC fallback. Re-running `npm install` on the target Windows machine resolves the platform dependency normally.
