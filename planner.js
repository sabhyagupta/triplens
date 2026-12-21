// The build inserts public data and parsing patterns from the Python planner.
globalThis.TripLensBrowser = (() => {
  const data = {"sources": {"season": {"island": "statewide", "topic": "climate", "text": "Across much of Hawaiʻi the warmer summer season runs roughly from May through October. Winter brings more frequent storms and cloud cover. These patterns describe long-term tendencies, with substantial regional variation.", "url": "https://www.weather.gov/hfo/climate_summary", "reviewed": "2026-12-18"}, "rain": {"island": "statewide", "topic": "climate", "text": "Mountains lift moist air on windward slopes, increasing cloud formation and rain. Many dry leeward locations receive much of their rain during a small number of winter storms. Rainfall can differ sharply between nearby places.", "url": "https://www.weather.gov/hfo/climate_summary", "reviewed": "2026-12-18"}, "summit": {"island": "maui", "topic": "climate", "text": "On Maui, the Haleakalā summit can be much colder than coastal Kīpahulu. Wind and cloud cover at high elevation can change rapidly. The park describes a temperature drop averaging about three degrees Fahrenheit per thousand feet of elevation gain.", "url": "https://www.nps.gov/hale/planyourvisit/weather.htm", "reviewed": "2026-12-18"}, "falls": {"island": "maui", "topic": "hiking", "text": "In Haleakalā National Park’s Kīpahulu district, the Pīpīwai Trail leads to a viewpoint for Waimoku Falls. Reaching the viewpoint involves two miles of hiking each way and about 800 feet of ascent on the outward journey.", "url": "https://www.nps.gov/hale/planyourvisit/hiking.htm", "reviewed": "2026-12-18"}, "refuge": {"island": "hawaii_island", "topic": "culture", "text": "A self-guided walk at Puʻuhonua o Hōnaunau National Historical Park explores the Royal Grounds and the place of refuge. The roughly half-mile route crosses crushed coral and lava rock. The Royal Grounds were historically reserved for Kona’s chiefs.", "url": "https://www.nps.gov/thingstodo/selfguidedtour.htm", "reviewed": "2026-12-18"}, "crater": {"island": "hawaii_island", "topic": "hiking", "text": "At Hawaiʻi Volcanoes National Park, the Kīlauea Iki hike connects rainforest with a crater floor formed by a cooled lava lake. Steep rocky sections involve a descent and climb of about 400 feet. The park rates the trail moderate to challenging.", "url": "https://www.nps.gov/thingstodo/ttd_kilauea_iki.htm", "reviewed": "2026-12-18"}, "rim": {"island": "hawaii_island", "topic": "dining", "text": "The Hawaiʻi Volcanoes National Park lodging page identifies The Rim Restaurant at Volcano House. The hotel sits on the edge of Kīlauea caldera along Crater Rim Drive West.", "url": "https://www.nps.gov/havo/planyourvisit/lodging.htm", "reviewed": "2026-12-18"}, "memorial": {"island": "oahu", "topic": "history", "text": "On Oʻahu, Pearl Harbor National Memorial interprets the attack of December 7, 1941. Its historical focus includes the experiences of people and communities affected by the attack.", "url": "https://www.nps.gov/perl/learn/historyculture/index.htm", "reviewed": "2026-12-18"}, "exhibits": {"island": "oahu", "topic": "sightseeing", "text": "The National Park Service lists outdoor interpretive displays and Remembrance Circle among the ways to explore Pearl Harbor National Memorial. The site also features visitor center exhibits.", "url": "https://www.nps.gov/perl/planyourvisit/things2do.htm", "reviewed": "2026-12-18"}}, "notes": {"kaloko": {"island": "hawaii_island", "url": "https://www.nps.gov/kaho/planyourvisit/things2do.htm", "text": "Kaloko-Honokōhau has trails and opportunities to watch wildlife near the coast.", "topic": "sightseeing", "reviewed": "2026-12-20"}, "puhe": {"island": "hawaii_island", "url": "https://www.nps.gov/puhe/planyourvisit/things2do.htm", "text": "Puʻukoholā Heiau offers outdoor walks and indoor exhibits on Hawaiian history.", "topic": "sightseeing", "reviewed": "2026-12-20"}, "volcano_weather": {"island": "hawaii_island", "url": "https://www.nps.gov/havo/planyourvisit/weather.htm", "text": "Kīlauea’s summit can be cool and wet in any season. Bring a warm layer and a rain shell.", "topic": "climate", "reviewed": "2026-12-20"}, "iao": {"island": "maui", "url": "https://dlnr.hawaii.gov/dsp/hiking/maui/iao-needle-lookout-trail-and-ethnobotanical-loop/", "text": "A paved walk leads to a view of ʻĪao Needle. Nonresidents should arrange an entry reservation in advance.", "topic": "sightseeing", "reviewed": "2026-12-20"}, "makena": {"island": "maui", "url": "https://dlnr.hawaii.gov/dsp/parks/maui/makena-state-park/0/", "text": "Mākena State Park has a white sand beach with views of the Puʻu Olaʻi cinder cone.", "topic": "sightseeing", "reviewed": "2026-12-20"}, "head": {"island": "oahu", "url": "https://dlnr.hawaii.gov/dsp/parks/oahu/diamond-head-state-monument/", "text": "Diamond Head’s summit route includes steep stairs. Nonresidents need entry and parking reservations.", "topic": "sightseeing", "reviewed": "2026-12-20"}, "pali": {"island": "oahu", "url": "https://dlnr.hawaii.gov/dsp/parks/oahu/nuuanu-pali-state-wayside/", "text": "The Nuʻuanu Pali lookout faces windward Oʻahu. Strong winds are common.", "topic": "sightseeing", "reviewed": "2026-12-20"}, "gallery": {"island": "oahu", "url": "https://www.nps.gov/perl/planyourvisit/things2do.htm", "text": "The Pearl Harbor visitor center includes two history galleries and a theater.", "topic": "sightseeing", "reviewed": "2026-12-20"}}, "windows": {"restaurant": 30, "dining": 30, "hiking": 90, "sightseeing": 90, "attraction": 90, "local_experience": 90, "culture": 90, "climate": 365, "history": 365, "travel_season": 365}, "islands": {"hawaii_island": "Hawaiʻi Island", "maui": "Maui", "oahu": "Oʻahu"}, "outings": {"hawaii_island": [["kaloko", "Start on the Kona coast", "Walk a coastal trail at Kaloko-Honokōhau before lunch. Leave the afternoon free for wildlife watching."], ["refuge", "Explore the Royal Grounds", "Take the self-guided walk at Puʻuhonua o Hōnaunau. Allow time for the crushed coral and lava rock surface."], ["crater", "Hike Kīlauea Iki", "Set aside the day for Hawaiʻi Volcanoes National Park. If conditions allow, descend through rainforest to the crater floor. Expect a demanding climb back."], ["puhe", "Visit Puʻukoholā Heiau", "Start with the museum exhibits, then walk outside if the weather cooperates. Check visitor center hours first."]], "maui": [["iao", "Walk through ʻĪao Valley", "Start at the lookout trail and explore the botanical loop. Check entry reservations before setting out."], ["makena", "Slow down at Mākena", "Plan a shoreline walk with views of Puʻu Olaʻi. Keep the afternoon open."], ["falls", "Follow the Pīpīwai Trail", "Reserve the day for Kīpahulu. The Waimoku Falls viewpoint is two miles each way, with about 800 feet of ascent on the way out."], ["summit", "Explore Haleakalā", "Plan a daytime summit visit. Take warm layers and switch to a low-elevation day if conditions change."]], "oahu": [["head", "Walk Diamond Head", "Plan a morning summit walk if you are comfortable with steep stairs. Check advance booking requirements first."], ["memorial", "Visit Pearl Harbor", "Spend the morning at the national memorial. Read about the 1941 attack, then leave time for reflection."], ["pali", "Look out over windward Oʻahu", "Visit Nuʻuanu Pali if conditions allow. Keep the afternoon free for a relaxed meal."], ["gallery", "Explore the history galleries", "Use the visitor center galleries and theater for an indoor day. Check program times before going."]]}, "months": {"jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6, "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12}, "month": "(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)", "amount": "(?:\\$|\\busd\\b)\\s*((?:\\d{1,3}(?:,\\d{3})+|\\d+)(?:\\.\\d{1,2})?)|\\b((?:\\d{1,3}(?:,\\d{3})+|\\d+)(?:\\.\\d{1,2})?)\\s*(?:\\$|usd\\b|dollars\\b)", "dates": "\\b(?<first>(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\\s+\\d{1,2}(?:st|nd|rd|th)?|\\d{1,2}(?:st|nd|rd|th)?\\s+(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)|\\d{1,2}(?:st|nd|rd|th)?)(?:,?\\s+(?<year>20\\d\\d))?\\s*(?:to|through|until|and|[-–—])\\s*(?<last>(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\\s+\\d{1,2}(?:st|nd|rd|th)?|\\d{1,2}(?:st|nd|rd|th)?\\s+(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)|\\d{1,2}(?:st|nd|rd|th)?)\\b(?:,?\\s+(?<endyear>20\\d\\d))?"}
  const day = 86400000
  const iso = ms => new Date(ms).toISOString().slice(0, 10)
  const normalize = s => s.toLowerCase().normalize('NFKD').replace(/[\u0300-\u036fʻ’‘']/g, '')
  const range = new RegExp(data.dates)
  const month = new RegExp(data.month)

  // Use UTC calendar dates so daylight saving changes never add or drop a night.
  function dates(text, today) {
    const found = range.exec(text)
    if (!found) return
    const {first, last, year, endyear} = found.groups
    const parts = [first, last].map(s => s.match(month)?.[0].slice(0, 3))
    if (!parts.some(Boolean)) return
    const m = data.months[parts[0] || parts[1]], n = data.months[parts[1] || parts[0]]
    const a = Number(first.match(/\d+/)[0]), b = Number(last.match(/\d+/)[0])
    const rollover = Number(n < m)
    const next = Number(100*m + a < 100*(today.getMonth()+1) + today.getDate())
    const y = Number(year) || (endyear ? Number(endyear)-rollover : today.getFullYear()+next)
    const start = Date.UTC(y,m-1,a), end = Date.UTC(Number(endyear)||y+rollover,n-1,b)
    if (end < start || new Date(start).getUTCDate() !== a || new Date(end).getUTCDate() !== b) return
    return {start, days: 1+(end-start)/day, from: iso(start), to: iso(end)}
  }

  function budget(text, span) {
    if (/\b(cad|aud|nzd|sgd|hkd)\b|(?:ca|au|c|a)\$|per (day|night)|daily budget/.test(text)) return
    const amounts = [...text.replace(range,' ').matchAll(new RegExp(data.amount,'g'))]
    if (amounts.length !== 1) return
    const amount = Number((amounts[0][1] || amounts[0][2]).replaceAll(',',''))
    if (!(amount > 0 && amount <= 100000000)) return
    const count = text.match(/\b(\d{1,2})\s+(people|adults|travell?ers|of us)\b/)
    const scope = /per person|each person|per traveler/.test(text) ? 'person' : 'group'
    const {days,from,to} = span
    return {from,to,days,nights:days-1,amount,currency:'USD',scope,
      travelers:count ? Math.max(1,Number(count[1])) : null, daily:Math.round(amount*100/days)/100}
  }

  function eligible(collection, today) {
    const midnight = Date.parse(iso(today))
    return Object.entries(collection).flatMap(([id,row]) => {
      const age = (midnight-Date.parse(row.reviewed))/day
      return age >= 0 && age < data.windows[row.topic] ? [{id,...row}] : []
    })
  }

  function response(status, message, route, claims=[], gaps=[], rounds=0) {
    return {status,message,route,claims,gaps,rounds,
      trace:['Browser',route,...(rounds ? ['Keyword search'] : []),'Result']}
  }

  function itinerary(text, choice, span, sources, today) {
    const island = choice || 'hawaii_island'
    if (span.days > 60) return response('clarify','Choose a planning window of 60 days or less.','clarify')
    const local = [...sources, ...eligible(data.notes,today)]
      .filter(row => row.island === island || row.island === 'statewide')
    const byId = new Map(local.map(row => [row.id,row]))
    const weather_sources = ['season','rain','volcano_weather','summit'].filter(id => byId.has(id))
    const used = new Set(weather_sources)
    const gentle = /wheelchair|limited mobility|no hik|easy walks only/.test(text)
    const options = data.outings[island].filter(([id]) =>
      byId.has(id) && !(gentle && ['crater','falls','head'].includes(id)))
    if (span.days <= 5) {
      const preferred = {hawaii_island:'crater',maui:'falls',oahu:'memorial'}[island]
      options.sort(([a],[b]) => Number(b===preferred)-Number(a===preferred))
    }
    const flex = [
      ['Weather backup','Move a rain-delayed outing here, or leave the afternoon unbooked.'],
      ['Stay close to your base','Explore your neighborhood and review the remaining budget.'],
      ['An open day','Revisit a favorite stop or keep the day free. Check current conditions first.']
    ]
    const days = Array.from({length:span.days}, (_,i) => {
      const date = iso(span.start+i*day)
      if (span.days >= 3 && !i) return {date,title:'Arrive and settle in',detail:'Check in, pick up groceries and confirm transport. Keep the evening free.',sources:[]}
      if (span.days >= 2 && i === span.days-1) return {date,title:'Departure',detail:'Leave time to check out, return transportation and reach the airport.',sources:[]}
      if (!options.length) {
        const [title,detail] = flex[0]
        flex.push(flex.shift())
        return {date,title,detail,sources:[]}
      }
      const [id,title,detail] = options.shift()
      const outing = {date,title,detail,sources:[id]}
      if (id === 'crater' && byId.has('rim')) {
        outing.detail += ' Consider The Rim at Volcano House afterward. Confirm availability and prices directly.'
        outing.sources.push('rim')
      }
      outing.sources.forEach(key => used.add(key))
      return outing
    })
    const cold = days.some(d => [11,12,1,2,3,4].includes(Number(d.date.slice(5,7))))
    let weather = !byId.has('season') ? 'No current seasonal summary is available. Check local forecasts before planning outdoor activities.'
      : cold ? 'Winter brings more frequent rainstorms and cloud cover. These dates suit flexible sightseeing better than a beach-only plan. Check forecasts before each outing.'
      : 'The warmer May–October season suits outdoor sightseeing. Keep a flexible day for local showers. Check conditions before hiking.'
    if (byId.has('volcano_weather')) weather += ' '+byId.get('volcano_weather').text
    if (byId.has('summit')) weather += ' Pack layers for the colder Haleakalā summit.'
    const money = budget(text,span)
    let assumption = 'Single-island draft. Confirm opening hours, access and reservations before booking.'
    if (gentle || /accessible|step.free/.test(text)) assumption += ' Accessibility is unverified.'
    if (!money) assumption += ' Include one total USD budget to see spending limits.'
    if (!used.size || !days.some(d=>d.sources.length)) assumption += ' No current reviewed outings match these dates and preferences.'
    return {...response('partial',assumption,'itinerary',[...used].map(id=>byId.get(id))),
      budget:money, itinerary:{island,name:data.islands[island],suggested:!choice,
        days,nights:days.length-1,weather,weather_sources,assumption}}
  }

  function lookup(text,island,docs) {
    const patterns = {
      hiking:/\bhik(e|ing)\b|trail|waimoku|crater|rainforest|kilauea/,
      dining:/restaurant|din(e|ing)|volcano house/,
      culture:/self.guided|royal grounds|hawaiian culture/,
      climate:/storm|season|leeward|summit|temperature|climate|weather/,
      history:/pearl harbor|wwii|commemorate/,
      sightseeing:/outdoors|exhibits|displays/
    }
    const topics = Object.keys(patterns).filter(key=>patterns[key].test(text))
    if (!topics.length || /airfare|flight|gluten.free/.test(text))
      return response('insufficient','No reviewed evidence covers this request.','unsupported')
    const linked = topics.includes('hiking') && topics.includes('dining') && /same (national )?park/.test(text)
    const features = ['rainforest','crater','waimoku','kilauea','pipiwai'].filter(f=>text.includes(f))
    const climateArea = island==='maui' && /summit|haleakala/.test(text) ? 'maui' : 'statewide'
    const pool = docs.filter(row => topics.includes(row.topic) &&
      (row.topic==='climate' ? row.island===climateArea : !island || row.island===island) &&
      (row.topic!=='hiking' || features.every(f=>normalize(row.text).includes(f))))
    const terms = new Set(text.match(/[a-z]{4,}/g))
    const score = row => [...terms].filter(word=>normalize(row.text).includes(word)).length
    pool.sort((a,b)=>score(b)-score(a))
    let claims = pool.slice(0,3), rounds=1
    if (linked) {
      const trail = pool.find(row=>row.topic==='hiking')
      const park = ['Hawaiʻi Volcanoes National Park','Haleakalā National Park'].find(name=>trail?.text.includes(name))
      claims = trail ? [trail] : []
      if (park) {
        rounds++
        const restaurant = pool.find(row=>row.topic==='dining' && row.island===trail.island && row.text.includes(park))
        if (restaurant) claims.push(restaurant)
      }
    }
    const gaps = topics.filter(t=>!claims.some(row=>row.topic===t))
    if (/open|closed|closure|hours|right now/.test(text)) gaps.push('current opening status')
    if (/wheelchair|accessible|mobility|step.free/.test(text)) gaps.push('accessibility')
    if (/vegetarian|vegan|allerg|halal|kosher|menu/.test(text)) gaps.push('dietary requirements')
    if (topics.includes('dining') && /tonight|availability|reserv|table/.test(text)) gaps.push('availability')
    if (/\$|price|cost/.test(text)) gaps.push('price')
    if (topics.includes('climate') && /tomorrow|forecast|today/.test(text)) gaps.push('forecast')
    const status = !claims.length ? 'insufficient' : gaps.length ? 'partial' : 'answer'
    return response(status,!claims.length ? 'No matching reviewed evidence was found.' :
      gaps.length ? 'Unconfirmed: '+gaps.join(', ') : 'From reviewed sources',
      linked?'dependent':'direct',claims,gaps,rounds)
  }

  function ask({question,island},today=new Date()) {
    const text = normalize(question)
    const locations = {hawaii_island:/\b(big|hawaii) island\b|kilauea|volcano house/,
      maui:/\b(maui|haleakala|waimoku)\b/,oahu:/\boahu\b|pearl harbor/}
    const choices = Object.keys(locations).filter(key=>locations[key].test(text))
    if (island && !choices.includes(island)) choices.push(island)
    if (choices.length>1 || (island && !Object.hasOwn(data.islands,island)) ||
      /\b(lanai|molokai|niihau|kahoolawe|kauai)\b/.test(text))
      return response('insufficient','Choose one supported island and check the location in your question.','unsupported')
    const docs = eligible(data.sources,today)
    if (/\b(trip|vacation|holiday|itinerary|budget|plan|planning|travel|visiting)\b/.test(text)) {
      const span = dates(text,today)
      if (span) return itinerary(text,choices[0],span,docs,today)
      if (/trip|itinerary|budget|vacation|plan/.test(text))
        return response('clarify','Enter a date range and a total budget, for example Dec 25–31 with $3,000 USD for two travelers.','clarify',[],['budget scope','duration','currency'])
    }
    return lookup(text,choices[0],docs)
  }
  return {ask,count:()=>eligible(data.sources,new Date()).length}
})()
