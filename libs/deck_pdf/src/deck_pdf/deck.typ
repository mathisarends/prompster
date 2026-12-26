#let songs = json(bytes(sys.inputs.at("songs")))
#let max_pages_input = sys.inputs.at("max_pages", default: "")
#let max_pages = if max_pages_input == "" { none } else { int(max_pages_input) }

#let page_width = 210mm
#let page_height = 297mm
#let margin_x = 2cm
#let margin_y = 1cm

#let rows = 5
#let cols = 3
#let card_size = 5cm

#let marking_padding = 1cm

#set page(
  width: page_width, height: page_height,
  margin: (x: margin_x, y: margin_y), fill: white,
)
#set text(font: ("Inter", "DejaVu Sans Mono"), weight: 600, fill: rgb("#f7f8fb"), lang: "de")
#set square(stroke: none)

// Positions mirror the 100-unit square used by the on-screen cards.
#let u = card_size / 100
#let ink = rgb("#111111")
#let silver = rgb("#dfdfdf")
#let muted = rgb("#b1b1b1")
#let at(x, y, body) = place(top + left, dx: x * u, dy: y * u, body)
#let card(fill, body) = box(width: card_size, height: card_size, clip: true, fill: fill, body)

#let record(diameter) = circle(
  radius: diameter / 2, stroke: 0.3 * u + rgb("#353537"),
  fill: gradient.conic(rgb("#090909"), rgb("#393939"), rgb("#101010"), rgb("#050505"),
    rgb("#090909"), rgb("#393939"), rgb("#101010"), rgb("#050505"), angle: 25deg),
)

#let qr_side(song) = card(ink)[
  #place(center + horizon, circle(
    radius: 43.825 * u, fill: rgb("#151515"), stroke: 0.35 * u + rgb("#2b2b2b"),
  ))
  #place(center + horizon, circle(
    radius: 41.025 * u, fill: rgb("#191919"), stroke: 0.35 * u + rgb("#242424"),
  ))
  #at(20, 20, box(
    width: 60 * u, height: 60 * u, radius: 3 * u,
    fill: white, inset: 0pt, clip: true, image(song.qr_file, width: 100%),
  ))
]

#let vinyl_disc(diameter, label) = box(width: diameter, height: diameter)[
  #place(center + horizon, record(diameter))
  #place(center + horizon, circle(radius: diameter * 0.12, fill: label))
  #place(center + horizon, circle(radius: diameter * 0.12 - 1.2 * u, stroke: 0.25 * u + black.transparentize(60%)))
  #place(center + horizon, circle(radius: diameter * 0.022, fill: rgb("#141414")))
]

#let compact_disc(diameter) = box(width: diameter, height: diameter)[
  #place(center + horizon, circle(
    radius: diameter / 2,
    fill: gradient.conic(
      rgb("#f4f4f6"), rgb("#c9ccd4"), rgb("#ffd9f0"), rgb("#d5f3ff"), rgb("#f4f4f6"),
      rgb("#b9bcc6"), rgb("#fff4c9"), rgb("#d9ffe6"), rgb("#f4f4f6"),
      angle: 20deg,
    ),
    stroke: 0.3 * u + rgb("#9a9da8"),
  ))
  #place(center + horizon, circle(
    radius: diameter * 0.2,
    fill: rgb("#e9eaee").transparentize(35%),
    stroke: 0.25 * u + rgb("#9a9da8"),
  ))
  #place(center + horizon, circle(radius: diameter * 0.11, stroke: 0.25 * u + rgb("#9a9da8")))
  #place(center + horizon, circle(radius: diameter * 0.075, fill: rgb("#3a3a40")))
]

#let tape_reel(diameter) = box(width: diameter, height: diameter)[
  #place(center + horizon, circle(radius: diameter / 2, fill: rgb("#f3efe6")))
  #place(center + horizon, circle(radius: diameter * 0.3, fill: rgb("#1b1b1d")))
  #for tooth in range(6) {
    place(center + horizon, rotate(tooth * 60deg, rect(
      width: diameter * 0.1,
      height: diameter * 0.56,
      fill: rgb("#f3efe6"),
    )))
  }
  #place(center + horizon, circle(radius: diameter * 0.12, fill: rgb("#1b1b1d")))
]

#let cassette(width, height, accent) = box(
  width: width,
  height: height,
  clip: true,
  radius: 2.2 * u,
  fill: rgb("#26262a"),
)[
  // label with two stripes
  #place(top + left, dx: 3 * u, dy: 3 * u, rect(
    width: width - 6 * u,
    height: height * 0.62,
    radius: 1.4 * u,
    fill: rgb("#f3ead7"),
  ))
  #place(top + left, dx: 3 * u, dy: 3 * u + height * 0.62 - 7.5 * u, rect(
    width: width - 6 * u,
    height: 2.2 * u,
    fill: accent,
  ))
  #place(top + left, dx: 3 * u, dy: 3 * u + height * 0.62 - 4.6 * u, rect(
    width: width - 6 * u,
    height: 1 * u,
    fill: accent,
  ))
  // window
  #place(top + left, dx: width * 0.2, dy: height * 0.25, rect(
    width: width * 0.6,
    height: height * 0.27,
    radius: 1.6 * u,
    fill: rgb("#101012"),
  ))
  #place(top + left, dx: width * 0.26, dy: height * 0.275, tape_reel(height * 0.22))
  #place(top + left, dx: width * 0.74 - height * 0.22, dy: height * 0.275, tape_reel(height * 0.22))
  // head opening
  #place(bottom + center, polygon(
    fill: rgb("#19191c"),
    (0pt, height * 0.24),
    (width * 0.09, 0pt),
    (width * 0.55, 0pt),
    (width * 0.64, height * 0.24),
  ))
  #for offset in (-0.12, 0.12) {
    place(bottom + center, dx: offset * width, dy: -height * 0.07, circle(
      radius: 1.3 * u,
      fill: rgb("#f3ead7").transparentize(30%),
    ))
  }
]


#let sleeve(song, era) = box(
  width: 44 * u, height: 44 * u, radius: if era == "DIG" { 4 * u } else { 0.8 * u },
  clip: true, fill: gradient.linear(rgb("#5f6675"), rgb("#272932"), angle: 45deg),
  if song.cover_file != none {
    image(song.cover_file, width: 100%, height: 100%, fit: "cover")
  } else {
    place(center + horizon, vinyl_disc(30 * u, silver))
  },
)

#let media(song, era) = {
  if era == "LP" {
    at(46, 8, vinyl_disc(42 * u, rgb("#f6bd76")))
  } else if era == "MC" {
    at(42, 14, cassette(46 * u, 30 * u, rgb("#53b4f1")))
  } else if era == "CD" {
    at(46, 8, compact_disc(42 * u))
  } else {
    for (i, level) in (17, 35, 57, 38, 72, 49, 26, 42, 23).enumerate() {
      let height = 0.41 * level
      at(60 + i * 3.25, 29 - height / 2, rect(
        width: 1.95 * u, height: height * u, radius: 1 * u, fill: rgb("#89e8c9"),
      ))
    }
  }
  let x = if era == "CD" { 14 } else { 12 }
  at(x, 7, rotate(-5deg, box(width: 44 * u, height: 44 * u)[
    #at(1, 1.5, rect(width: 44 * u, height: 44 * u, fill: black.transparentize(65%), radius: 1 * u))
    #if era == "CD" {
      at(-3.5, 0, rect(width: 4 * u, height: 44 * u, radius: 0.8 * u, fill: rgb("#dfe1e6")))
      for notch in range(5) {
        at(-3.5, 3 + notch * 8, rect(width: 4 * u, height: 2 * u, fill: rgb("#a9acb6")))
      }
    }
    #at(0, 0, sleeve(song, era))
  ]))
}

// Use a second line for long names, then truncate at a grapheme boundary.
#let fit(label, size, lines: 1, ..args) = context {
  let label = label.replace(regex("\s+"), " ")
  let width = 85 * u
  let line(s, value) = text(size: s, top-edge: "cap-height", ..args, value)
  let natural = measure(line(size, label)).width
  if natural <= width {
    line(size, label)
  } else {
    let fitted = calc.max(4.1 * u, size * (width / natural) * 0.995)
    if lines > 1 and measure(line(fitted, label)).width > width {
      let wrapped(value) = box(width: width)[
        #set align(center)
        #set par(leading: 1.1 * u)
        #line(4.4 * u, value)
      ]
      if measure(wrapped(label)).height <= lines * 5 * u {
        return wrapped(label)
      }
    }
    let chars = label.clusters().slice(0, calc.min(50, label.clusters().len()))
    let output = label
    while measure(line(fitted, output)).width > width and chars.len() > 0 {
      let _ = chars.pop()
      output = chars.join() + "…"
    }
    line(fitted, output)
  }
}

#let answer_side(song) = {
  let year = if song.release_year == "" { 0 } else { int(song.release_year) }
  let era = if year == 0 or year >= 2008 { "DIG" } else if year < 1982 { "LP" } else if year < 1992 { "MC" } else { "CD" }
  let light = color.hsl(song.hue * 1deg, song.saturation * 46%, 17%)
  card(gradient.linear((light, 0%), (ink, 61%), (ink, 100%), angle: 78deg))[
    #media(song, era)
    #place(top + center, dy: 56 * u, fit(song.title, 7 * u, lines: 2, tracking: -0.02em))
    #place(top + center, dy: 67 * u, fit(song.artist_names, 5.5 * u, fill: muted, weight: 400))
    #place(bottom + center, dy: -7 * u, text(
      size: 19 * u, top-edge: "cap-height", bottom-edge: "baseline", tracking: -0.045em, song.release_year,
    ))
  ]
}

#let marking_line = line(
  stroke: (paint: rgb("#8a8a8a"), thickness: 0.5pt),
  length: marking_padding / 2,
)

#let marking(angle) = {
  rotate(
    angle,
    reflow: true,
    box(
      width: marking_padding,
      height: card_size,
      stack(
        spacing: card_size,
        ..(marking_line,) * 2,
      ),
    ),
  )
}

#let marking_row(angle) = {
  (
    square(size: marking_padding),
    ..(marking(angle),) * cols,
    square(size: marking_padding),
  )
}

#let pad_page(page) = {
  let page_rows = page.chunks(cols)
  let padded_rows = page_rows.map(row => (marking(0deg), ..row, marking(180deg)))
  return (
    ..marking_row(90deg),
    ..padded_rows.flatten(),
    ..marking_row(270deg),
  )
}

#let get_pages(songs) = {
  let pages = ()

  for page in songs.chunks(rows * cols) {
    let qr_sides = ()
    let answer_sides = ()

    for song in page {
      qr_sides.push(qr_side(song))
      answer_sides.push(answer_side(song))
    }

    for _ in range(rows * cols - page.len()) {
      qr_sides.push(square(size: card_size))
      answer_sides.push(square(size: card_size))
    }

    // Mirror each row so both sides line up after duplex printing.
    let mirrored_answers = answer_sides.chunks(cols).map(row => row.rev()).flatten()

    pages.push(pad_page(qr_sides))
    pages.push(pad_page(mirrored_answers))
  }

  return pages
}

#let pages = get_pages(songs)
#let visible_pages = if max_pages == none { pages } else { pages.slice(0, calc.min(max_pages, pages.len())) }

#for (i, page) in visible_pages.enumerate() {
  if i != 0 { pagebreak() }
  grid(
    columns: cols + 2,
    ..page
  )
}
