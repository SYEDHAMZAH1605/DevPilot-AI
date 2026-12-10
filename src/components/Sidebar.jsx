import {
  Activity,
  Bot,
  ChevronDown,
  CircleHelp,
  Command,
  FolderKanban,
  GitBranch,
  LayoutDashboard,
  PanelLeftClose,
  PanelLeftOpen,
  Plus,
  Settings2,
  X,
} from 'lucide-react'

const primaryLinks = [
  { label: 'Overview', icon: LayoutDashboard, active: true },
  { label: 'All projects', icon: FolderKanban },
  { label: 'Agents', icon: Bot, badge: '5' },
  { label: 'Integrations', icon: GitBranch },
]

function Sidebar({
  collapsed,
  isMobileOpen,
  projects,
  selectedProjectId,
  onCollapse,
  onCreateProject,
  onSelectProject,
  onCloseMobile,
}) {
  return (
    <aside
      className={`sidebar ${collapsed ? 'sidebar--collapsed' : ''} ${
        isMobileOpen ? 'sidebar--mobile-open' : ''
      }`}
    >
      <div className="sidebar-brand">
        <a className="brand-lockup" href="#" aria-label="DevPilot home">
          <span className="brand-mark">
            <Command size={18} strokeWidth={2.2} />
          </span>
          {!collapsed && (
            <span className="brand-name">
              devpilot<span>.ai</span>
            </span>
          )}
        </a>
        <button
          className="icon-button sidebar-collapse"
          type="button"
          aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          onClick={onCollapse}
        >
          {collapsed ? <PanelLeftOpen size={17} /> : <PanelLeftClose size={17} />}
        </button>
        <button
          className="icon-button sidebar-mobile-close"
          type="button"
          aria-label="Close navigation"
          onClick={onCloseMobile}
        >
          <X size={18} />
        </button>
      </div>

      <button className="workspace-switcher" type="button" title="Personal workspace">
        <span className="workspace-avatar">S</span>
        {!collapsed && (
          <>
            <span className="workspace-switcher-copy">
              <strong>Personal workspace</strong>
              <small>Free plan</small>
            </span>
            <ChevronDown size={15} className="muted-icon" />
          </>
        )}
      </button>

      <button className="new-project-button" type="button" onClick={onCreateProject}>
        <Plus size={17} />
        {!collapsed && <span>New project</span>}
        {!collapsed && <span className="shortcut">⌘ N</span>}
      </button>

      <nav className="sidebar-nav" aria-label="Main navigation">
        {!collapsed && <p className="sidebar-label">Workspace</p>}
        {primaryLinks.map(({ label, icon: Icon, active, badge }) => (
          <button
            className={`nav-link ${active ? 'nav-link--active' : ''}`}
            key={label}
            type="button"
            title={collapsed ? label : undefined}
          >
            <Icon size={17} />
            {!collapsed && <span>{label}</span>}
            {!collapsed && badge && <span className="nav-badge">{badge}</span>}
          </button>
        ))}
      </nav>

      <div className="sidebar-projects">
        <div className="sidebar-section-heading">
          {!collapsed && <p className="sidebar-label">Recent projects</p>}
          <button
            className="icon-button tiny-icon-button"
            type="button"
            aria-label="Create project"
            title="Create project"
            onClick={onCreateProject}
          >
            <Plus size={15} />
          </button>
        </div>
        {projects.slice(0, 5).map((project) => (
          <button
            className={`project-link ${
              selectedProjectId === project.id ? 'project-link--active' : ''
            }`}
            key={project.id}
            type="button"
            title={collapsed ? project.name : undefined}
            onClick={() => onSelectProject(project.id)}
          >
            <span className={`project-glyph project-glyph--${project.tone}`}>
              {project.initials.slice(0, 1)}
            </span>
            {!collapsed && <span className="project-link-name">{project.name}</span>}
            {!collapsed && selectedProjectId === project.id && (
              <span className="project-active-dot" />
            )}
          </button>
        ))}
      </div>

      <div className="sidebar-bottom">
        <div className="usage-card">
          <div className="usage-card-top">
            <span className="usage-sparkle">✦</span>
            {!collapsed && (
              <span>
                <strong>AI credits</strong>
                <small>You've used 68% this month</small>
              </span>
            )}
          </div>
          {!collapsed && (
            <>
              <div className="usage-track">
                <span />
              </div>
              <button type="button" className="usage-upgrade">
                Upgrade plan <span>↗</span>
              </button>
            </>
          )}
        </div>
        <button className="nav-link" type="button" title={collapsed ? 'Help center' : undefined}>
          <CircleHelp size={17} />
          {!collapsed && <span>Help center</span>}
        </button>
        <button className="nav-link" type="button" title={collapsed ? 'Settings' : undefined}>
          <Settings2 size={17} />
          {!collapsed && <span>Settings</span>}
        </button>
        <div className="sidebar-user">
          <span className="user-avatar">SH</span>
          {!collapsed && (
            <span className="sidebar-user-copy">
              <strong>Syed Hamza</strong>
              <small>Personal account</small>
            </span>
          )}
          {!collapsed && <Activity size={15} className="muted-icon user-status" />}
        </div>
      </div>
    </aside>
  )
}

export default Sidebar
