/** Workbench app configuration: one page carries drawer, dashboards, chat, and composer. */

export default defineAppConfig({
  pages: ['pages/login/login', 'pages/index/index'],
  window: {
    backgroundTextStyle: 'light',
    navigationBarBackgroundColor: '#ffffff',
    navigationBarTitleText: 'DSH 随身工作台',
    navigationBarTextStyle: 'black',
  },
})
