import { useState } from 'react'
import { Activity, PanelRightClose, PanelRightOpen } from 'lucide-react'
import AgentActivity from './components/AgentActivity.jsx'
import AssistantPanel from './components/AssistantPanel.jsx'
import Sidebar from './components/Sidebar.jsx'
import Topbar from './components/Topbar.jsx'
import Workspace from './components/Workspace.jsx'
import { initialProjects } from './data/dashboard.js'
import './App.css'

function App() {
  const [projects, setProjects] = useState(initialProjects)
  const [selectedProjectId, setSelectedProjectId] = useState(initialProjects[0].id)
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false)
  const [mobileSidebarOpen, setMobileSidebarOpen] = useState(false)
  const [rightPanelOpen, setRightPanelOpen] = useState(true)

  const selectedProject = projects.find((project) => project.id === selectedProjectId)

  function createProject() {
    const project = {
      id: `project-${Date.now()}`,
      name: 'Untitled project',
      description: 'Your next idea starts here.',
      initials: 'UP',
      tone: 'violet',
      updated: 'Just now',
      status: 'New project',
      progress: 0,
      repo: 'No repository connected',
    }

    setProjects((currentProjects) => [project, ...currentProjects])
    setSelectedProjectId(project.id)
    setMobileSidebarOpen(false)
  }

  return (
    <div className="app-shell">
      {mobileSidebarOpen && (
        <button
          className="mobile-backdrop"
          type="button"
          aria-label="Close navigation"
          onClick={() => setMobileSidebarOpen(false)}
        />
      )}

      <Sidebar
        collapsed={sidebarCollapsed}
        isMobileOpen={mobileSidebarOpen}
        projects={projects}
        selectedProjectId={selectedProjectId}
        onCollapse={() => setSidebarCollapsed((collapsed) => !collapsed)}
        onCreateProject={createProject}
        onSelectProject={(projectId) => {
          setSelectedProjectId(projectId)
          setMobileSidebarOpen(false)
        }}
        onCloseMobile={() => setMobileSidebarOpen(false)}
      />

      <div className="app-main">
        <Topbar
          project={selectedProject}
          onOpenSidebar={() => setMobileSidebarOpen(true)}
          onToggleAssistant={() => setRightPanelOpen((open) => !open)}
          assistantOpen={rightPanelOpen}
        />

        <div className={`workspace-layout ${rightPanelOpen ? '' : 'workspace-layout--wide'}`}>
          <main className="workspace-main">
            <Workspace
              project={selectedProject}
              projects={projects}
              onCreateProject={createProject}
              onSelectProject={setSelectedProjectId}
            />
          </main>

          {rightPanelOpen ? (
            <aside className="right-rail">
              <AssistantPanel project={selectedProject} />
              <AgentActivity />
            </aside>
          ) : (
            <button
              className="assistant-reopen"
              type="button"
              onClick={() => setRightPanelOpen(true)}
            >
              <PanelRightOpen size={16} />
              <span>Show assistant</span>
            </button>
          )}
        </div>

        <div className="mobile-assistant-toggle">
          <button type="button" onClick={() => setRightPanelOpen((open) => !open)}>
            {rightPanelOpen ? <PanelRightClose size={17} /> : <Activity size={17} />}
            {rightPanelOpen ? 'Hide assistant' : 'Assistant & activity'}
          </button>
        </div>
      </div>
    </div>
  )
}

export default App
