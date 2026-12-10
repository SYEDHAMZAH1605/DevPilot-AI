import {
  ArrowDownRight,
  ArrowRight,
  ArrowUpRight,
  Check,
  ChevronRight,
  CircleDashed,
  Code2,
  Ellipsis,
  GitBranch,
  Plus,
  Sparkles,
  Star,
  Zap,
} from 'lucide-react'

const shortcuts = [
  { label: 'Build a feature', detail: 'Turn an idea into code', icon: Code2, tone: 'violet' },
  { label: 'Review code', detail: 'Find issues before ship', icon: Check, tone: 'blue' },
  { label: 'Fix a bug', detail: 'Debug with your agents', icon: Zap, tone: 'amber' },
]

function Workspace({ project, projects, onCreateProject, onSelectProject }) {
  return (
    <div className="workspace-content">
      <section className="welcome-section">
        <div className="welcome-copy">
          <div className="eyebrow"><span className="eyebrow-line" /> THURSDAY, DECEMBER 10, 2026</div>
          <h1>Good afternoon, <span>Hamza</span><span className="wave">✦</span></h1>
          <p>What are we building today?</p>
        </div>
        <button className="primary-button welcome-new-project" type="button" onClick={onCreateProject}>
          <Plus size={16} />
          New project
        </button>
      </section>

      <section className="prompt-launcher" aria-label="Start a task">
        <div className="prompt-launcher-top">
          <span className="prompt-icon"><Sparkles size={17} /></span>
          <span>Start with an idea, a task, or a question...</span>
          <span className="prompt-model">Gemini 2.5 Pro <ChevronRight size={13} /></span>
        </div>
        <div className="prompt-launcher-bottom">
          <span className="prompt-hint"><span className="prompt-green-dot" /> Agents ready to help</span>
          <button
            className="prompt-arrow-button"
            type="button"
            aria-label="Open AI assistant"
            onClick={() => document.querySelector('.assistant-input')?.focus()}
          >
            <ArrowRight size={17} />
          </button>
        </div>
      </section>

      <div className="section-heading">
        <div>
          <h2>Quick start</h2>
          <p>Pick a workflow and let your agents handle the busywork.</p>
        </div>
        <button className="text-button" type="button">
          View all <ArrowUpRight size={14} />
        </button>
      </div>

      <section className="shortcut-grid" aria-label="Quick start workflows">
        {shortcuts.map(({ label, detail, icon: Icon, tone }) => (
          <button className="shortcut-card" type="button" key={label}>
            <span className={`shortcut-icon shortcut-icon--${tone}`}><Icon size={18} /></span>
            <span className="shortcut-card-copy">
              <strong>{label}</strong>
              <small>{detail}</small>
            </span>
            <ArrowUpRight size={15} className="shortcut-arrow" />
          </button>
        ))}
      </section>

      <div className="section-heading projects-heading">
        <div>
          <h2>Recent projects</h2>
          <p>Your workspace, right where you left it.</p>
        </div>
        <button className="text-button" type="button">
          All projects <ArrowRight size={14} />
        </button>
      </div>

      <section className="project-grid" aria-label="Recent projects">
        {projects.slice(0, 3).map((item) => (
          <ProjectCard
            key={item.id}
            project={item}
            active={item.id === project?.id}
            onClick={() => onSelectProject(item.id)}
          />
        ))}
        <button className="project-create-card" type="button" onClick={onCreateProject}>
          <span className="project-create-icon"><Plus size={18} /></span>
          <strong>Create a new project</strong>
          <small>Start fresh or connect a repository</small>
        </button>
      </section>

      <section className="project-overview">
        <div className="project-overview-title">
          <div className={`project-glyph project-glyph--${project?.tone ?? 'violet'}`}>
            {(project?.initials ?? 'DP').slice(0, 1)}
          </div>
          <div>
            <div className="overview-title-row">
              <h2>{project?.name ?? 'Your workspace'}</h2>
              <span className="status-pill"><span /> {project?.status ?? 'Ready to start'}</span>
            </div>
            <p>{project?.description ?? 'Choose a project to see its latest activity.'}</p>
          </div>
          <button className="icon-button overview-more" type="button" aria-label="Project options">
            <Ellipsis size={18} />
          </button>
        </div>

        <div className="overview-stats">
          <div className="overview-stat">
            <span className="stat-label">Project health</span>
            <strong><span className="health-dot" /> Looking good</strong>
            <small><ArrowUpRight size={12} /> +8% this week</small>
          </div>
          <div className="overview-stat">
            <span className="stat-label">Open tasks</span>
            <strong>12 <small className="stat-trend"><ArrowDownRight size={12} /> 3</small></strong>
            <small>Across 4 agent runs</small>
          </div>
          <div className="overview-stat">
            <span className="stat-label">Latest commit</span>
            <strong><GitBranch size={14} /> feat/filters</strong>
            <small>by you · 12 min ago</small>
          </div>
        </div>

        <div className="progress-row">
          <div className="progress-label">
            <span><CircleDashed size={14} /> Sprint progress</span>
            <strong>{project?.progress ?? 0}%</strong>
          </div>
          <div className="progress-track"><span style={{ width: `${project?.progress ?? 0}%` }} /></div>
        </div>
      </section>

      <footer className="workspace-footer">
        <span><Star size={13} /> Built for focused work</span>
        <span>DevPilot AI <span className="footer-separator">·</span> Preview</span>
      </footer>
    </div>
  )
}

function ProjectCard({ project, active, onClick }) {
  return (
    <button
      className={`project-card ${active ? 'project-card--selected' : ''}`}
      type="button"
      onClick={onClick}
    >
      <div className="project-card-top">
        <span className={`project-card-mark project-card-mark--${project.tone}`}>
          {project.initials}
        </span>
        <span className="project-updated">{project.updated}</span>
        <Ellipsis size={16} className="project-card-menu" />
      </div>
      <strong className="project-card-name">{project.name}</strong>
      <span className="project-card-description">{project.description}</span>
      <div className="project-card-repo"><GitBranch size={12} /> {project.repo}</div>
      <div className="project-card-bottom">
        <span className={`project-status project-status--${project.tone}`}><span /> {project.status}</span>
        <span className="project-card-open"><ArrowUpRight size={14} /></span>
      </div>
    </button>
  )
}

export default Workspace
