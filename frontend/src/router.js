import { createRouter, createWebHashHistory } from 'vue-router'

const routes = [
    {
        path: '/login',
        name: 'Login',
        component: () => import('./views/Login.vue'),
    },
    {
        path: '/',
        component: () => import('./views/Layout.vue'),
        redirect: '/dashboard',
        children: [
            {
                path: 'dashboard',
                name: 'Dashboard',
                component: () => import('./views/Dashboard.vue'),
            },
            {
                path: 'projects',
                name: 'Projects',
                component: () => import('./views/Projects.vue'),
            },
            {
                path: 'projects/:projectId/board',
                name: 'Board',
                component: () => import('./views/Board.vue'),
                props: true,
            },
            {
                path: 'projects/:projectId/backlog',
                name: 'Backlog',
                component: () => import('./views/Backlog.vue'),
                props: true,
            },
            {
                path: 'projects/:projectId/roadmap',
                name: 'Roadmap',
                component: () => import('./views/Roadmap.vue'),
                props: true,
            },
            {
                path: 'my-work',
                name: 'MyWork',
                component: () => import('./views/MyWork.vue'),
            },
            {
                path: 'tasks/:taskId',
                name: 'TaskDetail',
                component: () => import('./views/TaskDetail.vue'),
                props: true,
            },
            {
                path: 'users',
                name: 'Users',
                component: () => import('./views/Users.vue'),
            },
            {
                path: 'logs',
                name: 'Logs',
                component: () => import('./views/Logs.vue'),
            },
        ],
    },
]

const router = createRouter({
    history: createWebHashHistory(),
    routes,
})

router.beforeEach((to, from, next) => {
    const token = localStorage.getItem('token')
    if (!token && to.name !== 'Login') {
        next({ name: 'Login' })
    } else {
        next()
    }
})

export default router
