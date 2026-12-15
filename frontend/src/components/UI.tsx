const paths = {
  customers: 'M15 21v-2a5 5 0 0 0-5-5H7a5 5 0 0 0-5 5v2M12 7a4 4 0 1 1-8 0 4 4 0 0 1 8 0M16 4a4 4 0 0 1 0 7m2 4q4 1 4 6',
  search: 'M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0m-2 5 6 6',
  spark: 'M10 4Q11 13 19 14Q11 15 10 23Q9 15 1 14Q9 13 10 4ZM19 1v7M15.5 4.5h7',
  payments: 'M4 5h16q2 0 2 2v10q0 2-2 2H4q-2 0-2-2V7q0-2 2-2ZM2 10h20M6 15h3',
  requests: 'M6 2h9l5 5v13q0 2-2 2H6q-2 0-2-2V4q0-2 2-2Zm8 0v6h6M8 12h8m-8 4h6',
  tasks: 'M20 12v7q0 2-2 2H5q-2 0-2-2V6q0-2 2-2h10M8 11l4 4L22 4',
  approvals: 'M12 2 3 6v5q0 7 9 11 9-4 9-11V6ZM8 12l3 3 5-6',
  refresh: 'M21 4v6h-6M3 20v-6h6M4 9a9 9 0 0 1 17 1M3 14a9 9 0 0 0 17 1',
  refund: 'M3 4v6h6M3 10a9 9 0 1 1 1 7M14 9h-3a1.6 1.6 0 0 0 0 3h2a1.6 1.6 0 0 1 0 3h-3m2-8v2m0 6v2',
  send: 'M22 2 2 10l8 4 4 8L22 2ZM10 14 22 2',
  case: 'M4 6h16q2 0 2 2v11q0 2-2 2H4q-2 0-2-2V8q0-2 2-2ZM8 6V3h8v3M2 12q10 4 20 0m-10 1v3',
  layers: 'M2 7 12 2l10 5-10 5ZM2 12l10 5 10-5M2 17l10 5 10-5',
  check: 'M4 12l5 5L20 6',
  close: 'M6 6l12 12M6 18 18 6',
  arrow: 'M6 18 18 6M7 6h11v11',
  book: 'M12 6Q7 3 2 5v15q5-2 10 1 5-3 10-1V5q-5-2-10 1v15',
}

export function Icon({name}: {name: keyof typeof paths}) {
  return <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor"
    strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"><path d={paths[name]}/></svg>
}

export function Badge({status}: {status: string}) {
  return <span className={'badge ' + status}>{status.replaceAll('_', ' ')}</span>
}

export function Avatar({name, id}: {name: string, id: number}) {
  return <span className={'avatar tint' + id % 4}>{name.trim().split(/\s+/).slice(0,2).map(n => n[0]).join('')}</span>
}
