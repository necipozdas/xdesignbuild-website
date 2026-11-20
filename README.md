# xdesignbuild.com

The public website for X Design Build. Everything in `public_html/` is what goes on Hostinger.

- Edit pages in `public_html/` (each page is one self-contained HTML file).
- `public_html/.htaccess` handles the 404 page, https/no-www, and redirects from old WordPress addresses.
- `.github/workflows/deploy.yml` uploads changes to Hostinger when `main` changes (needs the FTP secrets listed in that file).

Not in this repo (they stay on the server and are never deleted by the deploy):
`quote.php` (estimate form email handler) and the photos under `/wp-content/uploads/`.
