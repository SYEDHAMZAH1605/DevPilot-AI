import { Bell, ChevronRight, Menu, PanelRightClose, PanelRightOpen, Search } from 'lucide-react'

function Topbar({ project, onOpenSidebar, onToggleAssistant, assistantOpen }) {
  return (
    <header className="topbar">
      <button className="icon-button mobile-menu-button" type="button" onClick={onOpenSidebar}>
        <Menu size={19} />
      </button>
      <div className="breadcrumb">
        <span>Workspace</span>
        <ChevronRight size={14} />
        <strong>{project?.name ?? 'Overview'}</strong>
      </div>

      <div className="topbar-actions">
        <button className="search-trigger" type="button">
          <Search size={16} />
          <span>Search anything...</span>
          <kbd>⌘ K</kbd>
        </button>
        <button className="icon-button notification-button" type="button" aria-label="Notifications">
          <Bell size={17} />
          <span className="notification-dot" />
        </button>
        <span className="topbar-divider" />
        <button
          className="icon-button assistant-toggle"
          type="button"
          aria-label={assistantOpen ? 'Hide assistant panel' : 'Show assistant panel'}
          onClick={onToggleAssistant}
        >
          {assistantOpen ? <PanelRightClose size={17} /> : <PanelRightOpen size={17} />}
        </button>
      </div>
    </header>
  )
}

export default Topbar
