import { defineConfig } from 'vite'

export default defineConfig({
  root: '.',
  publicDir: 'public',
  build: {
    outDir: 'dist',
    sourcemap: true,
    minify: 'esbuild',
    target: 'es2022',
    cssCodeSplit: true,
    rollupOptions: {
      output: {
        manualChunks: {
          'rasterizer-core': ['src/core/math.ts', 'src/core/rasterizer.ts', 'src/core/pipeline.ts'],
          'ui-components': ['src/ui/components']
        }
      }
    }
  },
  server: {
    port: 3000,
    open: true
  }
})