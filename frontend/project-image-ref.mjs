// Pure references shared by renderers and image-library authoring.
export const projectImagePath = identifier => '/api/canvas-images/' + identifier;
export const projectImageName = asset => asset.name || 'Image ' + asset.id.slice(0, 8);
