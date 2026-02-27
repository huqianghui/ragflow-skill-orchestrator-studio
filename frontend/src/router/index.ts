import { createRouter, createWebHistory } from 'vue-router'

import PipelinePage from '../views/PipelinePage.vue'
import RunsPage from '../views/RunsPage.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', redirect: '/pipeline' },
    { path: '/pipeline', component: PipelinePage },
    { path: '/runs', component: RunsPage },
  ],
})

export default router
