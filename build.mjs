import {mkdirSync, copyFileSync} from 'node:fs';
mkdirSync('dist',{recursive:true});
copyFileSync('src/index.js','dist/index.js');
mkdirSync('py_modules/services',{recursive:true});
for(const name of ['setup_aw.py','watcher.py','kde.py','services/aw-server-rust.service','services/aw-watcher-steamos.service','services/aw-sync.service','services/deck-activitywatch.target']){
  copyFileSync(name,'py_modules/'+name);
}
