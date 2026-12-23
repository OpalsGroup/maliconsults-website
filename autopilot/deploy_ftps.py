"""
Deploy changed MALI site files to SiteGround over FTPS when a draft PR is merged.

Uploads only the files changed between two commits (passed as BEFORE_SHA/AFTER_SHA
by the workflow), filtered to real site files, into maliconsults.com's public_html.

Secrets (GitHub Actions):
    MALI_SFTP_HOST  server IP/hostname (e.g. 8.230.99.193)
    MALI_SFTP_USER  FTP account username (e.g. autopilot@maliconsults.com)
    MALI_SFTP_PASS  that FTP account's password
"""
import os, ssl, ftplib, subprocess, posixpath

ALLOW_PREFIX = ("insights/",)
ALLOW_EXACT = {"publications.html", "feed.xml", "sitemap.xml", "index.html"}


class FTP_TLS_Reuse(ftplib.FTP_TLS):
    def ntransfercmd(self, cmd, rest=None):
        conn, size = ftplib.FTP.ntransfercmd(self, cmd, rest)
        if self._prot_p:
            conn = self.context.wrap_socket(
                conn, server_hostname=self.host, session=self.sock.session)
        return conn, size


def changed_files():
    before = os.environ.get("BEFORE_SHA") or "HEAD~1"
    after = os.environ.get("AFTER_SHA") or "HEAD"
    try:
        out = subprocess.check_output(
            ["git", "diff", "--name-only", before, after], text=True)
    except subprocess.CalledProcessError:
        out = subprocess.check_output(
            ["git", "diff", "--name-only", "HEAD~1", "HEAD"], text=True)
    files = []
    for f in out.splitlines():
        f = f.strip()
        if not f or not os.path.exists(f):
            continue
        if f in ALLOW_EXACT or f.startswith(ALLOW_PREFIX):
            files.append(f)
    return files


def ensure_cwd(ftp, home, rel_dir):
    ftp.cwd(home)
    for part in rel_dir.strip("/").split("/"):
        if not part:
            continue
        try:
            ftp.cwd(part)
        except ftplib.error_perm:
            ftp.mkd(part); ftp.cwd(part)


def web_root(ftp):
    start = ftp.pwd()
    for path in ("public_html", "www/maliconsults.com/public_html",
                 "maliconsults.com/public_html", "."):
        try:
            ftp.cwd(start)
            if path != ".":
                ftp.cwd(path)
        except ftplib.error_perm:
            continue
        names = []
        try:
            names = [n.rsplit("/", 1)[-1] for n in ftp.nlst()]
        except ftplib.error_perm:
            pass
        if {"index.html", "publications.html", "insights"} & set(names):
            return ftp.pwd()
    raise SystemExit("[mali-deploy] could not locate public_html")


def main():
    files = changed_files()
    if not files:
        print("[mali-deploy] no site files changed; nothing to upload.")
        return
    host = os.environ["MALI_SFTP_HOST"]
    user = os.environ["MALI_SFTP_USER"]
    pw = os.environ["MALI_SFTP_PASS"]
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    ftp = FTP_TLS_Reuse(context=ctx)
    ftp.connect(host, 21, timeout=60)
    ftp.login(user, pw)
    ftp.prot_p()
    ftp.set_pasv(True)
    home = web_root(ftp)
    print(f"[mali-deploy] web root: {home}; files: {len(files)}")
    for rel in files:
        d = posixpath.dirname(rel)
        if d:
            ensure_cwd(ftp, home, d)
        else:
            ftp.cwd(home)
        with open(rel, "rb") as fh:
            ftp.storbinary("STOR " + posixpath.basename(rel), fh)
        print(f"[mali-deploy] uploaded {rel}")
    ftp.quit()
    print(f"[mali-deploy] done. Remember to flush the SiteGround Dynamic Cache.")


if __name__ == "__main__":
    main()
