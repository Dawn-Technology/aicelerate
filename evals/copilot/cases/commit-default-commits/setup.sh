sed -i.bak "s#'m/d/Y'#'Y-m-d'#" src/export.php && rm src/export.php.bak
git add -A
