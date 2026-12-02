import { minify } from "terser";
import { defineConfig } from "vite";
import type { Plugin } from "vite";

/**
 * Minify the bundle fully, then collapse the indentation in the templates.
 *
 * Vite does not minify whitespace in an ES library build, so this plugin runs
 * terser itself after Vite finishes. After that, the only line breaks left are
 * inside template literals (the Lit html and css templates) and in license
 * comments. HTML and CSS treat a line break plus indentation as one space.
 */
function minifyBundle(): Plugin {
  return {
    name: "pricebuddy-minify",
    apply: "build",
    enforce: "post",
    async generateBundle(_options, bundle) {
      for (const chunk of Object.values(bundle)) {
        if (chunk.type !== "chunk") {
          continue;
        }
        const result = await minify(chunk.code, {
          module: true,
          compress: { passes: 2 },
          mangle: true,
          format: { comments: /@license|SPDX-License-Identifier/ },
        });
        if (!result.code) {
          throw new Error(`Terser returned no code for ${chunk.fileName}`);
        }
        chunk.code = result.code.replace(/\n\s+/g, " ");
      }
    },
  };
}

// Build one self-contained ES module, with Lit bundled in, into the
// integration. Home Assistant serves that file. Nothing loads from a CDN.
export default defineConfig(({ mode }) => ({
  plugins: mode === "development" ? [] : [minifyBundle()],
  build: {
    lib: {
      entry: "src/pricebuddy-deals-card.ts",
      formats: ["es"],
      fileName: () => "pricebuddy-deals-card.js",
    },
    outDir: "../custom_components/pricebuddy/frontend",
    emptyOutDir: false,
    target: "es2021",
    minify: false,
    sourcemap: false,
    rollupOptions: {
      output: { inlineDynamicImports: true },
    },
  },
}));
