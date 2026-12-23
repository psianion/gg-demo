// The changelog: releases newest first, on the road to 1.0 (0.x versions), each written up from its
// major pull requests. The product repo has no numbered release yet, so the list is empty and the page
// points to the roadmap.

export interface Release {
  version: string;
  kind: 'Update' | 'Hotfix';
  date: string;
  summary: string;
  notes: { heading: string; items: string[] }[];
  sample: boolean;
}

export const releases: Release[] = [];
