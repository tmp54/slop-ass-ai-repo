import { createRouter, createWebHistory } from 'vue-router'

import { useSessionStore } from '@stores/session'

export const router = createRouter({
  history: createWebHistory(),
  // Back and forward restore the old position; any other navigation starts at the top.
  scrollBehavior: (_to, _from, saved) => saved ?? { top: 0 },
  routes: [
    {
      path: '/',
      name: 'login',
      component: () => import('@views/LoginView.vue'),
      meta: { public: true, title: 'Sign in' },
    },
    {
      path: '/handoffs',
      name: 'list',
      component: () => import('@views/HandoffListView.vue'),
      meta: { title: 'Handoffs' },
    },
    {
      path: '/handoffs/new',
      name: 'new',
      component: () => import('@views/NewHandoffView.vue'),
      meta: { title: 'New handoff' },
    },
    {
      path: String.raw`/handoffs/:id(\d+)`,
      name: 'handoff',
      component: () => import('@views/HandoffView.vue'),
      props: (r) => ({ id: Number(r.params.id) }),
    },
    {
      path: '/:pathMatch(.*)*',
      name: 'not-found',
      component: () => import('@views/NotFoundView.vue'),
      meta: { public: true, title: 'Page not found' },
    },
  ],
})

router.beforeEach((to) => {
  const signedIn = !!useSessionStore().current
  if (!to.meta.public && !signedIn) {
    return { name: 'login' }
  }
  if (to.name === 'login' && signedIn) {
    return { name: 'list' }
  }
})

// HandoffView sets its own title once the handoff has loaded.
router.afterEach((to) => {
  document.title = typeof to.meta.title === 'string' ? `${to.meta.title} · Handoff` : 'Handoff'
})
