import React from 'react';

// Workspace retains role evaluation, draft state and all operation ownership.
export function RecipeRevisionActions({ editable, busy, source, can, blocked, dirty, state, save, transition }) {
  return (
      <div className="recipe-actions"><button disabled={!editable || busy} onClick={save}>{source ? 'Save new revision' : 'Create recipe'}</button>
        {source?.status === 'draft' && <button disabled={!can('engineer') || blocked || dirty || !state.gates.editing.allowed} onClick={() => transition('submit')}>Submit for approval</button>}
        {source?.status === 'in_review' && <><button disabled={!can('approver') || blocked || !state.gates.approval.allowed} onClick={() => transition('approve')}>Approve for production</button>
          <button disabled={!can('approver') || blocked || !state.gates.approval.allowed} onClick={() => transition('reject')}>Reject revision</button></>}
        {source?.status === 'approved' && <button disabled={!can('approver') || blocked || dirty || !state.gates.approval.allowed} onClick={() => transition('withdraw')}>Withdraw approval</button>}
      </div>
  );
}

export function RecipeChangeHistory({ recipeAudit }) {
  return <><h2>Change history</h2><table className="recipe-history"><thead><tr><th>Time / user</th><th>Action</th><th>Reason / changes</th></tr></thead><tbody>
        {recipeAudit.map(event => <tr key={event.id}><td>{event.timestamp}<br />{event.actor}</td><td>{event.operation} · revision ID {event.revision_id}</td><td>{event.details.reason}
          {event.details.changes?.map(change => <div key={change.field}><strong>{change.field}</strong>: {JSON.stringify(change.before)} → {JSON.stringify(change.after)}</div>)}</td></tr>)}
      </tbody></table></>;
}
