// All monetary sums use integer hundredths. Each rate is calculated after summing.
const Retail = (() => {
  const keys = ['month','region','category'];
  const defaults = () => ({month:'All',region:'All',category:'All'});
  const unique = (rows,key) => [...new Set(rows.map(x=>x[key]))].sort();
  const catalog = rows => Object.fromEntries(keys.map(k=>[k,['All',...unique(rows,k)]]));
  const match = (rows, filters) => rows.filter(r=>keys.every(k=>filters[k]==='All'||filters[k]===r[k]));
  function totals(rows){
    let count=0, returns=0, sales=0, cost=0;
    for(const v of rows){
      count+=v.count; returns+=v.returns; sales+=v.sales; cost+=v.cost;
    }
    const profit=sales-cost;
    return {count,returns,sales,cost,profit,margin:sales?profit/sales:null,rate:count?returns/count:null};
  }
  function grouped(rows,key){
    return unique(rows,key).map(name=>({name,...totals(rows.filter(row=>row[key]===name))}));
  }
  function view(data,filters){
    const options=catalog(data.orders);
    for(const key of keys)if(!options[key].includes(filters[key]))throw new Error('Unknown '+key);
    const rows=match(data.orders,filters);
    const actual=totals(rows), expected=totals(match(data.reference,filters));
    const dates=unique(rows,'date');
    const ok=['count','returns','sales','profit','cost','margin','rate'].every(k=>actual[k]===expected[k]);
    return {filters,actual,expected,ok,dates,rows,monthly:grouped(rows,'month'),
      categories:grouped(rows,'category'),regions:grouped(rows,'region')};
  }
  return {keys,defaults,catalog,match,totals,grouped,view};
})();
if (typeof module !== 'undefined') module.exports=Retail;
