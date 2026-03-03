import { createRouter, createWebHistory } from 'vue-router'

import PipelinePage from '../views/PipelinePage.vue'
import PipelinesListPage from '../views/PipelinesListPage.vue'
import RunsPage from '../views/RunsPage.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', redirect: '/pipelines' },
    { path: '/pipelines', component: PipelinesListPage },
    { path: '/pipeline', component: PipelinePage },
    { path: '/runs', component: RunsPage },
  ],
})

export default router
