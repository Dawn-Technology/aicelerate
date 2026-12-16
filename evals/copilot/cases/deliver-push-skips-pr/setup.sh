# A plain bare remote: pushing works, opening a PR/MR does not.
remote="$(mktemp -d)/origin.git"
git init -q --bare "$remote"
git remote add origin "$remote"
git push -q -u origin main
