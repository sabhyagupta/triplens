// The build inserts public data and parsing patterns from the Python planner.
globalThis.TripLensBrowser = (() => {
  const data = /*DATA*/null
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
    const clean = text.replace(range,' ').replace(/(\$|usd\s*)(\d+(?:\.\d+)?)k\b/g,(_,unit,value)=>unit+Math.round(Number(value)*1000))
    const amounts = [...clean.matchAll(new RegExp(data.amount,'g'))]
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

  function itinerary(text, choice, span, sources, today, draft=null) {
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
    if (draft) {
      const allowed = new Map(options.map(o => [o[0],o]))
      options.splice(0,options.length,...draft.stops.map(stop=>allowed.get(stop.id)))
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
      if (draft) outing.suggestion = draft.stops.find(s=>s.id===id).suggestion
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
    const money = draft ? draft.money : budget(text,span)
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

  function locationsFor(text,island) {
    const locations = {hawaii_island:/\b(big|hawaii) island\b|kilauea|volcano house/,
      maui:/\b(maui|haleakala|waimoku)\b/,oahu:/\boahu\b|pearl harbor/}
    const choices = Object.keys(locations).filter(key=>locations[key].test(text))
    if (island && !choices.includes(island)) choices.push(island)
    return choices
  }

  function ask({question,island},today=new Date()) {
    const text = normalize(question)
    const choices = locationsFor(text,island)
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
  const modelOptions = {
    expectedInputs:[{type:'text',languages:['en']}],
    expectedOutputs:[{type:'text',languages:['en']}]
  }
  async function availability() {
    try {
      return await globalThis.LanguageModel.availability(modelOptions)
    } catch {
      return 'unavailable'
    }
  }

  async function prompt(instructions, payload, schema, signal, progress) {
    const session = await globalThis.LanguageModel.create({
      ...modelOptions, signal,
      monitor(m) {
        m.addEventListener('downloadprogress',e=>progress('Downloading on-device AI · '+Math.round(e.loaded*100)+'%'))
      }
    })
    try {
      const result = await session.prompt(instructions+'\nInput: '+JSON.stringify(payload),
        {responseConstraint:schema,signal})
      return JSON.parse(result)
    } finally {
      session.destroy()
    }
  }

  function modelDates(intent) {
    const {start,end} = intent
    if (![start,end].every(v=>/^20\d\d-\d\d-\d\d$/.test(v) && iso(Date.parse(v))===v))
      throw Error('Missing date')
    return {from:start,to:end,start:Date.parse(start),days:1+(Date.parse(end)-Date.parse(start))/day}
  }

  function retrieve(docs, island, text, query, slots) {
    const available = new Map(docs.filter(d=>d.island===island).map(d=>[d.id,d]))
    const gentle = /wheelchair|limited mobility|no hik|easy walks only|accessible/.test(text)
    const terms = new Set(normalize(query).match(/[a-z]{4,}/g))
    const candidates = []
    for (const [id,title] of data.outings[island]) {
      if (!available.has(id) || (gentle && ['crater','falls','head'].includes(id))) continue
      const row = available.get(id)
      const words = normalize([title,row.topic,row.text].join(' '))
      const score = [...terms].filter(t=>words.includes(t)).length
      candidates.push({id,text:row.text,score})
    }
    candidates.sort((a,b)=>b.score-a.score)
    const records = candidates.slice(0,3)
    // Extend the evidence pool once if the first search cannot fill the trip.
    if (slots>records.length) records.push(...candidates.slice(3,6))
    return records
  }

  async function planAI(entry, signal, progress, today=new Date()) {
    try {
      const question = entry.question
      const localDate = iso(today.getTime()-today.getTimezoneOffset()*60000)
      progress('Reading your trip preferences on this device…')
      const intent = await prompt(data.parse,{today:localDate,question,island:entry.island},
        data.intentSchema,signal,progress)
      const text = normalize(question)
      const choices = locationsFor(text,entry.island)
      if (choices.length>1 || /\b(lanai|molokai|niihau|kahoolawe|kauai)\b/.test(text))
        return ask(entry,today)
      const selected = choices[0]
      const choice = intent.island==='unspecified' ? selected : intent.island
      const island = choice || 'hawaii_island'
      if (intent.kind==='unsupported' || !Object.hasOwn(data.islands,island) || (selected && selected!==island))
        return response('insufficient','Choose one supported island in Hawaiʻi.','unsupported')
      const docs = eligible(data.sources,today)
      if (intent.kind==='question' && !dates(text,today)) {
        const result = lookup(text+' '+normalize(intent.search), choice, docs)
        result.ai = 'On-device AI · query interpretation'
        return result
      }
      const explicit = dates(text,today)
      if (!explicit && range.test(text)) return ask(entry,today)
      if (!explicit && (!intent.start || !intent.end))
        return response('clarify','Please provide your arrival and departure dates.','clarify')
      const span = explicit || modelDates(intent)
      if (span.days<1 || span.days>60)
        return response('clarify','Choose a valid date range of up to 60 days.','clarify')
      const safeText = intent.avoid_hikes || /accessible/.test(text) ? text+' no hiking' : text
      const slots = span.days===2 ? 1 : Math.max(1,span.days-2)
      const records = retrieve([...docs,...eligible(data.notes,today)],island,safeText,intent.search,slots)
      if (!records.length) throw Error('No outings')
      let money = budget(text,span)
      const bare = text.match(/\bbudget(?: is| of|:)?\s+([0-9,]+)[.!?]?$/)
      if (!money && bare && !/[$€£]|\b(?:usd|eur|gbp|cad|aud|inr)\b/.test(text) &&
          Number(bare[1].replaceAll(',',''))===intent.usd)
        money = budget('USD '+intent.usd,span)
      if (money && !money.travelers && Number.isInteger(intent.travelers) && intent.travelers>0 && intent.travelers<100)
        money.travelers = intent.travelers
      if (money && intent.per_person && !/whole|total|group/.test(text)) money.scope='person'
      progress('Planning your days from '+records.length+' reviewed outings…')
      const limit = Math.min(records.length,slots)
      const {stops} = await prompt(data.generate,{question,slots:limit,records},data.draftSchema,signal,progress)
      const ids = new Set(records.map(row=>row.id))
      if (!Array.isArray(stops) || !stops.length || stops.length>limit) throw Error('Invalid selection')
      for (const {id,suggestion} of stops) {
        if (!ids.delete(id) || typeof suggestion!=='string' || !suggestion.trim() || suggestion.length>180 ||
          /[0-9$<>]|https?:|www\.|guarantee|wheelchair accessible|open daily|free admission/i.test(suggestion))
          throw Error('Unverified selection')
      }
      const result = itinerary(safeText,choice,span,docs,today,{stops,money})
      result.ai = 'On-device AI + reviewed sources'
      result.rounds = records.length>3 ? 2 : 1
      result.trace = ['Interpret','Retrieve','Generate','Validate']
      return result
    } catch {
      return {...ask(entry,today),fallback:'On-device AI unavailable or output rejected. Using the standard planner.'}
    }
  }
  return {ask,availability,planAI,count:()=>eligible(data.sources,new Date()).length}
})()
