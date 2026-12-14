// @ts-check
import { readFile } from 'node:fs/promises';
import { defineConfig } from 'astro/config';
import sitemap from '@astrojs/sitemap';

// 운영 도메인 (2026-11-23 확정). 이 한 줄이 canonical·OG·sitemap·JSON-LD·llms.txt 의 기준이다.
export const SITE_URL = 'https://nammunoptical.com';

/** @type {URL | undefined} */
let buildDir;

export default defineConfig({
  site: SITE_URL,
  trailingSlash: 'always',
  // 사이트 CSS는 gzip 5KB 안팎이라 인라인해 렌더 차단 요청(왕복 1회)을 없앤다. Pretendard @font-face는 Base.astro에서 별도 비차단 파일로 뺐다.
  build: { format: 'directory', inlineStylesheets: 'always' },
  integrations: [
    {
      name: 'guide-sitemap-dates',
      hooks: {
        'astro:build:generated': ({ dir }) => {
          buildDir = dir;
        },
      },
    },
    sitemap({
      filter: (page) => !page.includes('/404'),
      async serialize(item) {
        const { pathname } = new URL(item.url);
        if (!buildDir || !pathname.startsWith('/guide/') || pathname === '/guide/') return item;

        // 가이드 frontmatter의 updated는 Article JSON-LD의 dateModified로 출력된다.
        const html = await readFile(new URL(`.${pathname}index.html`, buildDir), 'utf8');
        const jsonLd = html.match(/<script type="application\/ld\+json">([^<]*)<\/script>/)?.[1];
        const article = jsonLd && JSON.parse(jsonLd)['@graph']?.find(
          (/** @type {{ '@type': string }} */ node) => node['@type'] === 'Article',
        );
        // dateModified는 시간대가 붙은 전체 형식이다. 사이트맵 lastmod는 날짜만 둔다(W3C Datetime 허용 형식).
        return article?.dateModified ? { ...item, lastmod: String(article.dateModified).slice(0, 10) } : item;
      },
    }),
  ],
});
