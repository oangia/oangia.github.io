class GitHubBackup {
  constructor(database, apiBase = 'https://api.github.com') {
    this.db = database;
    this.apiBase = apiBase.replace(/\/+$/, '');
  }

  static parseRepo(repoInput) {
    const clean = repoInput
      .trim()
      .replace(/^https?:\/\/github\.com\//i, '')
      .replace(/\.git$/, '')
      .replace(/\/+$/, '');
    const [owner, repo] = clean.split('/');
    if (!owner || !repo) throw new Error('Use user/repo format.');
    return { owner, repo };
  }

  async createZip(repoInput, onStatus = null) {
    const { owner, repo } = GitHubBackup.parseRepo(repoInput);

    if (onStatus) onStatus('Fetching repo info...');
    const repoRes = await fetch(`${this.apiBase}/repos/${owner}/${repo}`);
    if (!repoRes.ok) throw new Error(`Repo error (${repoRes.status})`);
    const branch = (await repoRes.json()).default_branch || 'main';

    if (onStatus) onStatus('Fetching file tree...');
    const treeRes = await fetch(
      `${this.apiBase}/repos/${owner}/${repo}/git/trees/${encodeURIComponent(branch)}?recursive=1`
    );
    if (!treeRes.ok) throw new Error(`Tree error (${treeRes.status})`);
    const blobs = ((await treeRes.json()).tree || []).filter(item => item.type === 'blob');

    const zip = new JSZip();
    let done = 0;
    for (const item of blobs) {
      const blobJson = await (await fetch(item.url)).json();
      zip.file(`${repo}/${item.path}`, (blobJson.content || '').replace(/\s/g, ''), { base64: true });
      done++;
      if (onStatus) onStatus(`Downloading ${done}/${blobs.length}...`);
    }

    if (onStatus) onStatus('Zipping...');
    const blob = await zip.generateAsync({ type: 'blob', compression: 'DEFLATE' });
    return new File([blob], `${repo}-${branch}.zip`, { type: 'application/zip' });
  }

  async backupToSupabase(repoInput, onStatus = null) {
    if (!this.db) throw new Error('Database not connected.');
    const zipFile = await this.createZip(repoInput, onStatus);
    return this.db.upload(zipFile, zipFile.name, (current, total) => {
      if (onStatus) {
        onStatus(total > 1 ? `Uploading chunk ${current}/${total}...` : 'Uploading...');
      }
    });
  }
}
