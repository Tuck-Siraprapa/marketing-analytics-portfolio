const assert=require('node:assert/strict'), fs=require('node:fs')
let dom={};global.document={getElementById:id=>dom[id]??={value:({mo:'All',ch:'All',s:80,cost:5,margin:250})[id]}}
eval(fs.readFileSync('Investor_Dashboard.html','utf8').split('<script>')[1].split('</script>')[0])
assert.match(dom.focus.innerHTML,/2,432/);assert.match(dom.clv.innerHTML,/220.2/);
for(let c of ['All','Paid','Referral','Organic'])for(let m of ['All',1,2,3,4,5,6]){
dom.mo.value=m;dom.ch.value=c;document.oninput()
assert(!JSON.stringify(dom).includes('NaN'));assert.match(dom.result.innerHTML,/2 percentage/)
}
dom.cost.value=10;document.oninput();assert.match(dom.result.innerHTML,/4 percentage/)
console.log('28 views and sensitivity checks passed')
