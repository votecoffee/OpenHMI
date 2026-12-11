import React from 'react';
import { saveRecipePolicy, setRecipeSimulatorPermit } from './recipe-api.mjs';

export function RecipePolicyEditor({ policy, setPolicy, catalog, blocked, perform, state, reason }) {
  return <details className="recipe-policy"><summary>Recipe change policy</summary>
      {['editing', 'approval', 'loading'].map(operation => <div key={operation}><label><input type="checkbox" checked={policy[`${operation}_enabled`]} onChange={event => setPolicy({ ...policy, [`${operation}_enabled`]: event.target.checked })} />{operation} enabled</label>
        <label>{operation} permit tag<select value={policy[`${operation}_permit_tag`] || ''} onChange={event => setPolicy({ ...policy, [`${operation}_permit_tag`]: event.target.value || null })}>
          <option value="">No application permit</option>{catalog.tags.filter(tag => tag.type === 'boolean').map(tag => <option key={tag.name}>{tag.name}</option>)}</select></label></div>)}
      <button disabled={blocked} onClick={() => perform(async () => {
        const result = await saveRecipePolicy(policy, state.change_policy.version, reason); setPolicy(result.policy); return result;
      })}>Save change policy</button>
      <button disabled={blocked} onClick={() => perform(() => setRecipeSimulatorPermit(true, reason))}>Set simulator recipe permit true</button>
      <button disabled={blocked} onClick={() => perform(() => setRecipeSimulatorPermit(false, reason))}>Set simulator recipe permit false</button>
      <table className="recipe-history"><tbody>{state.audit.filter(event => ['policy_changed', 'simulator_permit'].includes(event.operation)).map(event => <tr key={event.id}>
        <td>{event.timestamp}</td><td>{event.actor}</td><td>{event.operation}</td><td>{event.details.reason}</td></tr>)}</tbody></table>
    </details>;
}
