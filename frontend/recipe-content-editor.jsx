import React from 'react';
import { RecipePicture } from './recipe-controls.jsx';
import { ParameterEditor } from './recipe-parameters.jsx';

export function RecipeContentEditor({ editable, busy, code, source, content, setCode, setDirty, update, upload }) {
  return <>
      <fieldset disabled={!editable || busy}><legend>Recipe content — saves create a new draft revision</legend>
        <div className="recipe-content-fields"><label>Recipe code<input value={code} disabled={!!source} onChange={event => { setCode(event.target.value); setDirty(true); }} /></label>
          <label>Recipe title<input value={content.title} onChange={event => update({ ...content, title: event.target.value })} maxLength={120} /></label>
          <label>Description<textarea value={content.description} onChange={event => update({ ...content, description: event.target.value })} maxLength={2000} /></label></div>
        <div className="recipe-image-editor"><RecipePicture content={content} /><label>Recipe image (PNG/JPEG)<input type="file" accept="image/png,image/jpeg" onChange={upload} /></label>
          <button onClick={() => update({ ...content, image_id: null })}>Remove image from draft</button></div>
      </fieldset>
      <ParameterEditor content={content} update={update} disabled={!editable || busy} />
  </>;
}
