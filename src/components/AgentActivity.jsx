import { ArrowUpRight, Check, Code2, FlaskConical, GitPullRequest, ListTodo, MoreHorizontal } from 'lucide-react'
import { activityItems } from '../data/dashboard.js'

const agentIcons = {
  review: GitPullRequest,
  code: Code2,
  test: FlaskConical,
  plan: ListTodo,
}

function AgentActivity() {
  return (
    <section className="activity-panel">
      <div className="panel-heading">
        <div>
          <h2>Agent activity</h2>
          <p>Your team is making progress.</p>
        </div>
        <button className="icon-button" type="button" aria-label="Activity options">
          <MoreHorizontal size={18} />
        </button>
      </div>
      <div className="activity-list">
        {activityItems.map((item, index) => {
          const Icon = agentIcons[item.icon]
          return (
            <div className="activity-item" key={item.id}>
              <div className={`activity-icon activity-icon--${item.icon}`}>
                <Icon size={14} />
              </div>
              <div className="activity-item-copy">
                <div className="activity-agent-line">
                  <strong>{item.agent}</strong>
                  {item.status === 'running' ? (
                    <span className="activity-running"><span /> Working</span>
                  ) : (
                    <span className="activity-complete"><Check size={10} /> Done</span>
                  )}
                </div>
                <p>{item.task}</p>
                <div className="activity-meta"><span>{item.detail}</span><span>{item.time}</span></div>
              </div>
              {index === 0 && <span className="activity-live-line" />}
            </div>
          )
        })}
      </div>
      <button className="activity-view-all" type="button">
        View all activity <ArrowUpRight size={14} />
      </button>
    </section>
  )
}

export default AgentActivity
