# Masterwork · Drafting Blue

Use the solid folding-rule MW to identify Masterwork. Use the construction drawing to illustrate it. The M and W share a 10° arm, with two measurement ticks centered between its hinge pins.

[Visual guide](brand-guide.pdf) · [Package preview](preview.png)

## Choose an asset

| Placement | File | Size or behavior |
| --- | --- | --- |
| Repository heading | [Light banner](github/readme-light.svg) · [Dark banner](github/readme-dark.svg) | 1280 × 336, scalable |
| GitHub social preview | [PNG](github/social-preview.png) · [Editable SVG](github/social-preview.svg) | 1280 × 640 |
| Portfolio gallery cover | [Editable SVG](portfolio/card.svg) | 4:3 at 480, 800 and 1200 px wide |
| Case-study cover | [Desktop SVG](portfolio/hero.svg) · [Mobile SVG](portfolio/hero-mobile.svg) | 16:9 desktop at 960 and 1600 px wide, 800 × 800 mobile |
| Portfolio social preview | [Editable SVG](portfolio/social-card.svg) | 1200 × 630 |
| Header or slide with project name | [Light lockup](identity/lockup-light.svg) · [Dark lockup](identity/lockup-dark.svg) | Outlined wordmark beside symbol |
| Square placement with name | [Light stacked logo](identity/stacked-light.svg) · [Dark stacked logo](identity/stacked-dark.svg) | Centered two-line arrangement |
| Project icon at 24 px and larger | [Light mark](identity/mark-light.svg) · [Dark mark](identity/mark-dark.svg) | Transparent full-detail SVG |
| Project pill or favicon at 16 px | [Light micro mark](identity/micro-light.svg) · [Dark micro mark](identity/micro-dark.svg) | Simplified single-pin artwork |
| One-color reproduction | [Black mark](identity/mark-black.svg) · [White mark](identity/mark-white.svg) · [Black lockup](identity/lockup-black.svg) · [White lockup](identity/lockup-white.svg) | Single solid fill with transparent counters |
| Raster fallback | [Light mark PNG](identity/mark-light-512.png) · [Dark mark PNG](identity/mark-dark-512.png) · [Light lockup PNG](identity/lockup-light-1072.png) · [Dark lockup PNG](identity/lockup-dark-1072.png) | Transparent 512 px square marks and 1072 × 300 lockups |

## Color, type and spacing

| Color | sRGB | Role |
| --- | --- | --- |
| Drafting blue | `#294CCB` | Primary mark on drawing paper and field for the gallery card |
| Drawing paper | `#ECF2FF` | Light surface, reversed mark on drafting blue and body text on midnight |
| Light blue | `#A9C2FF` | Mark and technical annotations on midnight |
| Midnight | `#152749` | Dark surface and body text on drawing paper |

The primary logo pairs have calculated contrast ratios of **6.26:1** for drafting blue on drawing paper and **8.35:1** for light blue on midnight. Low-opacity grid lines serve as decoration. Use solid text for dimensions and other information readers need.

The wordmark is outlined Avenir Next Demi Bold. All logo files include their lettering as paths. Use Avenir Next or a system sans for supporting text and Menlo, Consolas or a system monospace for commands and measurements. Start with one hinge-hole diameter of clear space around the visible artwork. At widths below about 132 px, use the standalone mark and render the name in interface text if needed.

The seamless [light](patterns/grid-light.svg) and [dark](patterns/grid-dark.svg) grid tiles are 96 px square with 24 px subdivisions. Keep grids around illustrations and under large graphics. Use the plain surfaces behind body copy. The [CSS tokens](tokens/masterwork.css) are scoped to `.masterwork-brand`; the [JSON tokens](tokens/colors.json) carry the color values, theme roles and grid settings. Set `data-mw-theme="light"` or `"dark"` on a branded component to match the portfolio theme.

## GitHub

From the root README, this markup uses the repository-relative assets. The descriptive alt text also works when images are unavailable.

```html
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/brand/github/readme-dark.svg">
  <img src="assets/brand/github/readme-light.svg"
       alt="Masterwork — expert review and change shaping for Claude Code."
       width="1280">
</picture>
```

The repository social preview is a separate upload under **Settings → General → Social preview**. Choose `github/social-preview.png`. The supplied 1280 × 640 PNG is below GitHub’s 1 MB limit. [GitHub social preview documentation](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/customizing-your-repositorys-social-media-preview)

## Portfolio

Use the text-free card alongside the gallery’s project title. When the same link already has the visible name “Masterwork”, the cover can use `alt=""`. For a standalone image, use “Masterwork folding-rule monogram on cobalt graph paper.” The [light topic pill](portfolio/pill-light.svg) and [dark topic pill](portfolio/pill-dark.svg) pair the small mark with the Masterwork name. For a native chip in the portfolio’s design system, use the 16 px micro SVG beside the visible label “Masterwork”.

Masterwork owns the editable SVGs. The full design handoff contains the seven delivery images and a registry with their dimensions, byte sizes, and suggested alt text. In the Portfolio repo, record the published keys in `src/assets.json` and keep the small icons used by the interface with the site code.

Use `images/projects/masterwork/v1/` in the `portfolio-assets` bucket for the first artwork revision. The examples below assume that prefix is available on the site. Prepend the configured asset origin when serving it from a separate domain.

**Project gallery**

```html
<img src="/images/projects/masterwork/v1/card-800.webp"
     srcset="/images/projects/masterwork/v1/card-480.webp 480w,
             /images/projects/masterwork/v1/card-800.webp 800w,
             /images/projects/masterwork/v1/card-1200.webp 1200w"
     sizes="(min-width: 1024px) 33vw, (min-width: 768px) 50vw, 100vw"
     width="1200" height="900" alt="" loading="lazy">
```

**Case-study cover**

```html
<picture>
  <source media="(max-width: 767px)"
          srcset="/images/projects/masterwork/v1/hero-mobile-800.webp"
          width="800" height="800">
  <img src="/images/projects/masterwork/v1/hero-1600.webp"
       srcset="/images/projects/masterwork/v1/hero-960.webp 960w,
               /images/projects/masterwork/v1/hero-1600.webp 1600w"
       sizes="100vw" width="1600" height="900"
       style="display:block;max-width:100%;height:auto"
       alt="Blueprint of the Masterwork folding rule showing its 10-degree shared arm.">
</picture>
```

Use the 1200 × 630 `social-card.png` from the design handoff as the project page’s Open Graph image. Set `og:image` to the absolute public URL after deployment, `og:image:width` to `1200`, and `og:image:height` to `630`. Use the project artwork inside the portfolio’s existing navigation and page layout.

## Project favicon and touch icons

For a dedicated Masterwork page or site that uses project-level browser branding, copy the complete `web/` folder to a public path such as `/brand/masterwork/web/`. The ICO contains individual 16, 32 and 48 px frames. The 16 px PNG and scalable favicon use the single-pin drawing. The app and touch icons have opaque backgrounds.

```html
<link rel="icon" href="/brand/masterwork/web/favicon.ico" sizes="16x16 32x32 48x48">
<link rel="icon" href="/brand/masterwork/web/favicon.svg" type="image/svg+xml" sizes="any">
<link rel="apple-touch-icon" href="/brand/masterwork/web/apple-touch-icon.png" sizes="180x180">
<link rel="manifest" href="/brand/masterwork/web/site.webmanifest">
```

The browser-mode manifest references the included 192 and 512 px PNGs by relative path. The portfolio gallery can use the project mark independently of its site-wide browser icon.
