import { defineConfig, type UserConfigExport } from '@tarojs/cli'

/**
 * WeChat-only Taro build. The first release ships the WeChat Mini Program
 * target only (docs/001-mobile-workbench/intent.md): H5 and web migrations are
 * outside this release, so no h5 build chain is configured.
 */
export default defineConfig<'webpack5'>(async () => {
  const config: UserConfigExport<'webpack5'> = {
    projectName: 'mobile-workbench',
    date: '2026-9-17',
    designWidth: 750,
    deviceRatio: {
      640: 2.34 / 2,
      750: 1,
      828: 1.81 / 2,
      375: 2,
    },
    sourceRoot: 'src',
    outputRoot: 'dist',
    plugins: [],
    defineConstants: {},
    copy: { patterns: [], options: {} },
    framework: 'react',
    compiler: {
      type: 'webpack5',
      prebundle: { enable: false },
    },
    mini: {
      miniCssExtractPluginOption: {},
      commonChunks: ['runtime', 'vendors', 'taro', 'common'],
      addChunkPages(pages) {
        pages.set('pages/index/index', ['common'])
      },
    },
  }
  return config
})
