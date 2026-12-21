// Run after python -m pages.build, with the reviewed December 2026 snapshot.
const assert = require('node:assert/strict')
const fs = require('node:fs')
require('../site/planner.js')
const now = new Date('2026-12-20T12:00:00Z')
const ask = (question, island, date=now) => TripLensBrowser.ask({question,island},date)
for (const suite of ['cases','regression','holdout']) {
  const rows = fs.readFileSync('corpus/'+suite+'.jsonl','utf8').trim().split('\n')
  for (const line of rows) {
    const c = JSON.parse(line)
    const a = ask(c.question)
    assert.equal(a.status,c.status,c.id)
    assert.deepEqual(a.claims.map(x=>x.id).sort(),c.required.sort(),c.id)
    for (const gap of c.gaps || []) assert(a.gaps.includes(gap),c.id)
  }
}
const request = 'i sm plsnning st trip to Hawaii, between 25 dec to 31 dec my budget is 3000$'
const a = ask(request)
assert.equal(a.budget.daily,428.57)
assert.equal(a.itinerary.days.length,7)
assert.equal(a.itinerary.nights,6)
assert(a.itinerary.weather.includes('Winter'))
assert(a.itinerary.days.some(d=>d.sources.includes('crater')))
assert.equal(ask(request,'maui').itinerary.island,'maui')
assert.equal(ask('Trip to Oʻahu Dec 25 to Jan 2 $3,000 per person').budget.to,'2027-01-02')
assert.equal(ask('Trip January 1 to May 1').status,'clarify')
assert.equal(ask('Trip Feb 30 to March 4').status,'clarify')
assert.equal(ask('Trip Dec 25–31 $300 per night').budget,undefined)
assert.equal(ask('Trip June 8–12, 2027').itinerary.days.length,5)
assert.equal(ask('Restaurant at Volcano House',null,new Date('2027-01-17T12:00Z')).status,'insufficient')
assert.equal(ask(request,null,new Date('2028-01-01T12:00Z')).claims.length,0)
const january = ask('plan a trip in Jan 26-jan31 and budget is 4000$')
assert.equal(january.budget.amount,4000)
assert.equal(january.budget.daily,666.67)
assert.equal(january.itinerary.nights,5)
assert.deepEqual(january.itinerary.days.map(d=>d.date),
  [26,27,28,29,30,31].map(day=>'2027-01-'+day))
assert.equal(ask('Trip Jan26-Jan32 $4000').status,'clarify')
console.log('19 questions, date parsing, spending, destinations and expiry passed')
