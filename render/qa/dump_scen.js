// Дамп затверджених сценаріїв галереї в JSON (для регресійного порівняння з Python-рендером).
const H=m=>{const [a,b]=m.split(':');return a*60+ +b};const R=(a,b)=>[H(a),H(b)];
const S=require('./scen-data.js')({R,H});
require('fs').writeFileSync(process.argv[2],JSON.stringify(S));
