#!/bin/sh
# Builds the deployable app into public/ and a test copy (fake Firebase) into .fbtest/
set -e
cd "$(dirname "$0")/.."
python3 build/make_fb.py
npx esbuild build/src/fb.js --bundle --format=iife --minify --target=es2020 --outfile=public/fb.js --log-level=warning
cp -r build/static/* public/
python3 build/make_icons.py public
rm -rf .fbtest && mkdir -p .fbtest/__/firebase && cp -r public/* .fbtest/
echo '{"projectId":"test","apiKey":"x","authDomain":"test.firebaseapp.com"}' > .fbtest/__/firebase/init.json
npx esbuild build/src/fb.js --bundle --format=iife --target=es2020 --outfile=.fbtest/fb.js --log-level=warning \
  --alias:firebase/app=./build/fakes/misc.js --alias:firebase/ai=./build/fakes/misc.js \
  --alias:firebase/auth=./build/fakes/auth.js --alias:firebase/firestore=./build/fakes/firestore.js --alias:firebase/messaging=./build/fakes/messaging.js
grep -q "identitytoolkit" public/fb.js || { echo "public/fb.js is not the real Firebase build"; exit 1; }
if grep -q "FAKEFS" public/fb.js; then echo "test fakes leaked into public/fb.js"; exit 1; fi
echo "build ok"
