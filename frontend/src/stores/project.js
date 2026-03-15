import { defineStore } from 'pinia'
import api from '../api.js'

export const useProjectStore = defineStore('project', {
    state: () => ({
        projects: [],
        currentProject: null,
    }),
    actions: {
        async fetchProjects() {
            const { data } = await api.get('/projects')
            this.projects = data
        },
        async setCurrentProject(project) {
            this.currentProject = project
        },
        async createProject(form) {
            const { data } = await api.post('/projects', form)
            this.projects.unshift(data)
            return data
        },
        async deleteProject(id) {
            await api.delete(`/projects/${id}`)
            this.projects = this.projects.filter(p => p.id !== id)
            if (this.currentProject?.id === id) {
                this.currentProject = null
            }
        },
    },
})
