// Writes each animation delay marked {{period:offset}} in a scene as a plain number, from the clock at draw time.
// The delay is minus the loop's phase now, so a backdrop drawn again carries on from where each loop was and
// never starts over. To the millisecond: a redraw lands each loop exactly where it already was, where whole
// seconds put a fast-moving visitor back by up to a second. The number is written out because a delay read from
// var() restarted loops.
export const stamp = (svg: string, nowMs: number): string => {
  const now = nowMs / 1000

  return svg.replace(/\{\{(\d+):(\d+)\}\}/g, (_, p: string, o: string) => {
    const period = Number(p)
    const phase = Number(((((now - Number(o)) % period) + period) % period).toFixed(3))

    return phase === 0 || phase === period ? '0' : `-${phase}`
  })
}
