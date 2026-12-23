/* Optional independent replay of the exact JavaScript module in dist/index.html.
   Run "node check_filters.cjs" before python validate.py if source changes. */
const fs=require("node:fs"), path=require("node:path"), crypto=require("node:crypto");
const {strict:assert}=require("node:assert");
const engine=require("./src/logic.js");
const file=rel=>path.join(__dirname,rel);
const page=fs.readFileSync(file("dist/index.html"));
const html=page.toString("utf8");
assert(html.includes("<script>"+fs.readFileSync(file("src/logic.js"),"utf8").replace(/\r\n/g,"\n")+"</script>"),"Build the dashboard before testing.");
const data=JSON.parse(html.match(/id="dataset">([^<]+)<\/script>/)[1]);
const catalog=engine.catalog(data.orders);
const rows=[];
for(const month of catalog.month)for(const region of catalog.region)for(const category of catalog.category){
  const f={month,region,category}, v=engine.view(data,f);
  assert(v.ok,"KPI mismatch for "+JSON.stringify(f));
  for(const slice of [v.monthly,v.regions,v.categories]){
    assert.deepEqual(engine.totals(slice),v.actual);
  }
  rows.push({...f,...v.actual});
}
const reset=engine.view(data,engine.defaults());
assert.deepEqual(reset.actual,engine.totals(data.orders));
assert.throws(()=>engine.view(data,{...engine.defaults(),region:"Unknown"}),/Unknown region/);
const empty=rows.find(o=>o.month==="2026-05" && o.category==="Office" && o.region==="West");
assert.equal(empty.count,0);
assert.equal(empty.margin,null);
assert.equal(empty.rate,null);
const only=rows.find(o=>o.month==="2026-02" && o.category==="Accessories" && o.region==="East");
assert.equal(only.sales,0);
assert.equal(only.margin,null);
assert.equal(only.rate,1);
const out={sha256:crypto.createHash("sha256").update(page).digest("hex"),units:"Amounts in hundredths of a CU. Rates are fractions.",rows};
fs.mkdirSync(file("evidence"),{recursive:true});
fs.writeFileSync(file("evidence/observed.json"),JSON.stringify(out,null,2)+"\n");
console.log(rows.length+" filter combinations matched Task 2. Monthly, category and region subtotals also passed.");
