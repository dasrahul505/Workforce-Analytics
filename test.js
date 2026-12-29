// Run with node test.js to exercise the dashboard without a browser.
const assert=require('node:assert')
const elements={}
const document={getElementById:id=>elements[id]??={value:'',add(){}}}
function Option(){}
eval(require('fs').readFileSync('dashboard/QueueReview.html','utf8').split('<script>')[1].split('</script>')[0])
console.log(elements.cards.innerHTML,elements.insight.textContent)
elements.queue.value='Complaints'
elements.queue.onchange()
assert(elements.cards.innerHTML.includes('>86<'))
elements.day.value='2099-01-01'
elements.day.onchange()
assert(elements.insight.textContent.includes('No calls'))
elements.reset.onclick()
assert(elements.cards.innerHTML.includes('>800<'))
