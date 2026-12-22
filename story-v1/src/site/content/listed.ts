// Sample content shows while the site runs in development, so the layout can be reviewed. A production
// build leaves it out.
export const listed = (x: { sample: boolean }) => !x.sample || import.meta.env.DEV;
