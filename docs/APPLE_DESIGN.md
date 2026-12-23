# Apple-inspired interface design system

Original interface guidance inspired by Apple's design principles. Do not copy Apple screens or assets.

## Principles
- Clarity: one primary task per view, clear labels, visible units.
- Deference: data is the focus; chrome stays quiet.
- Depth: restrained layers, subtle borders, clear surface hierarchy.
- Consistency: shared spacing, typography, controls, and chart patterns.
- Accessibility: semantic HTML, keyboard access, visible focus, contrast, reduced motion.

## Visual language
- Canvas: warm neutral off-white; near-black in dark mode if added later.
- Surfaces: white with thin neutral borders.
- Accent: restrained system blue for primary actions and selected states.
- Status: green healthy, amber warning, red failed. Always pair color with text.
- Typography: system font stack; concise titles; tabular numerals for KPIs.
- Shape: 14–18px card radius; pill controls only for compact filters.
- Motion: 150–220ms transitions; no decorative animation.

## Layout
Desktop: 236px sidebar and flexible content column. Tablet: compact navigation. Mobile: single column.
Dashboard order: title/date range, KPI summary, activity chart, quality/reconciliation, recent transactions.

## Components
KPI cards, labelled charts, filter controls, accessible tables, loading skeletons, empty/error states, and a persistent “Synthetic data” label.

Never imply demo values are live banking data. Do not fabricate growth percentages. Show “—” when a comparison is unavailable.
