import { useEffect, useState } from 'react';
import { reloadApp, watchForNewBuild } from './newBuild';

/**
 * "A new version is available" with an Update button, once a newer build is
 * deployed. Asked rather than done: a reload in the middle of an edit would
 * throw away what was being typed. Fixed at the bottom, above the content.
 */
export function UpdatePrompt() {
  const [available, setAvailable] = useState(false);

  useEffect(() => watchForNewBuild(() => setAvailable(true)), []);

  if (!available) return null;
  return (
    <div className="update-prompt alert alert-info" role="status">
      <span>A new version is available</span>
      <button type="button" className="btn btn-primary btn-sm" onClick={reloadApp}>
        Update
      </button>
    </div>
  );
}

/**
 * The running version and a Reload button, at the foot of the menu: the hard
 * refresh a home-screen app has no gesture for.
 */
export function AppVersion() {
  const [version, setVersion] = useState<string | null>(null);

  useEffect(() => {
    fetch('/api/health')
      .then((response) => (response.ok ? response.json() : null))
      .then((health) => setVersion(health?.version ?? null))
      .catch(() => setVersion(null));
  }, []);

  return (
    <div className="app-version">
      <span>{version ? `Version ${version}` : 'Version unknown'}</span>
      <button type="button" className="btn btn-quiet btn-sm" onClick={reloadApp}>
        Reload
      </button>
    </div>
  );
}
