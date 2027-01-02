---
title: "I Just Wanted to Know What Charging Costs Me"
date: "2027-01-02"
author: "pmoscode"
description: "I was looking for an app to keep track of charging my EV. The one I found was buggy, so I wrote my own. And then a server. And then a price catalog."
tags: ["app", "ios", "ev", "golang"]
categories: ["computer"]
image: "img/server.png"
---

I drive an electric car, and I wanted an app that answers a simple question: what does charging actually cost me? Per
month, per 100 km, at home and on the road.

There are apps for that. I even found one that came pretty close. It was a bit buggy, though, and some things I wanted
just weren't in there. So in October I did what I usually do in this situation: I started writing my own.

It's called **Stromspur**, which is German for something like "power trail". It was supposed to be one small app. By now
it's an app, a server and a public price catalog. Well...

<!--more-->

## What bugged me

I don't want to bash the other app, so I won't name it. The idea was good, and I took quite a bit of inspiration from
it. But a few things kept annoying me.

The time of a charging session was cut off in the list as soon as a badge needed the space. One of my places claimed
"0 charging sessions" although I had two sessions there. And my favorite: I gave it the receipt of a charge at Aldi, and
it put the charging point in the town where the company has its registered office. The address of the charger was on the
receipt too. It just picked the wrong one.

Then there was my wish list:

- battery level before and after charging, and how long it took
- a map with all public chargers, where I can mark favorites
- receipts straight from a photo or a PDF
- starting an entry *before* charging and finishing it later, right afterwards or in the evening
- no user account

## The app

![Overview of a month in the app](img/app-dashboard.png "One month at a glance") ![List of charging sessions](img/app-sessions.png "The charging sessions")

*(The app is in German only for now. All screenshots show sample data.)*

The first commit is from October 14th. Stromspur is a native iOS app in SwiftUI. The data lives on the phone and syncs
through my own iCloud, so there is no account and no server that knows where I charge.

The overview shows the month as a battery: green is home, orange is public, blue is work. Below that are the average price
and the cost per 100 km. That last number was harder than I expected. If the battery was at 80% at one odometer reading
and at 30% at the next, a simple "energy divided by distance" is quite wrong. With a 77 kWh battery, a difference
of 10% is about 8.5 kWh at the charger. Over 300 km that's almost 3 kWh/100 km of error. So the app corrects for the
battery level if it knows it, and writes "preliminary" next to the number if it doesn't trust it yet.

I usually start the entry before I plug in, with everything I already know at that point. The app keeps it as a draft.
When the car is done, or in the evening at the latest, I open it again and fill in the rest.

### Receipts

Typing in receipts is boring, so the app reads them. My first test "receipt" was two photos of the charger's display,
taken at an angle, with reflections. One had the amount and the address, the other one the energy and the price per kWh.

The text recognition runs on the phone. It read "ALDI" as "ALOI", and "51s" as "515". A set of rules sorts out most of
this, and when they aren't sure, Apple's on-device model gets a try. At the end there's a simple check: does
kWh times price match the amount? For my Aldi charge that's 6.6483 × 0.44 = 2.93 €. Fits.

Card numbers are blacked out before the image is saved. And yes, this time the charger is where the charger is.

### The map

The stations come from the register of the Bundesnetzagentur, the German network agency. It's one big CSV file with
more than 116,000 charging devices at around 75,000 locations. The app downloads it and builds its own small database
from it, so the map doesn't need a server.

It worked nicely until November. Then the download suddenly failed, because the agency had switched the file from UTF-8 to
ISO-8859-1. My parser was looking for the column "Straße" and couldn't find it anymore. Tripped up by an ß. Very German.

## "But what does it cost there?"

With the map in place, the next question was obvious. I could see all the chargers, but not their prices.

The good news: operators in the EU have to publish their prices. In Germany this happens on a platform called Mobilithek. The
bad news: there's no single list. There are lots of separate feeds, one per operator or platform, and you have to
subscribe to them one by one. That's nothing a phone should do.

So, after Christmas, I started on a server.

![The web map of the Stromspur server with all of Germany](img/server.png "The server comes with its own web map")

It's a single Go program with a SQLite database. It collects the register, the price feeds and the data from
[Ladekrone](https://github.com/uekala/ladekrone), a great open source project that already prepares many of these
feeds. It throws everything together and serves it as an API and as a web map. Right now that's about 78,000
stations.

The throwing together was the interesting part. The price feeds don't know the numbers from the register. So the server
has to guess which price belongs to which charger: first by the ID of the charging point, then by operator within
150 meters, and as a last resort by location and power. About 60% of the stations in the register have a price now.

The data isn't always great either. If you look closely at the map, you'll find a few chargers in the middle of the
North Sea. One of them belongs to Karlsruhe, according to its address. Another one, from the Bielefeld public utility,
sits at exactly 55° north, 5° east. I think somebody was in a hurry there. (And no, I won't make the Bielefeld joke.)

### Prices on the phone

![Map in the app with prices per kWh](img/app-map.png "Prices on the map") ![Details of a single station](img/app-station.png "A single station")

If you want, the app connects to such a server and shows the prices on the map. The cheapest ones in view are
highlighted.

I wanted the server to learn as little as possible. It gets the map section, rounded to roughly 10 km. When I enter a
charging session, the app asks for the prices of that *day*, not of that minute, because station plus exact time would
basically be the session itself.

There is also a tariff check. It takes my past sessions and calculates what they would have cost with each of the 25
charging tariffs on the list, including the monthly fee.

![The tariff check](img/app-tariffcheck.png "Would another tariff have been cheaper?")

In the sample data, the EnBW tariff without a monthly fee wins, and the one with the highest fee would have cost 15 €
more. For a single charge, that's no surprise.

## The Aldi problem

Of all operators, the one from my very first receipt was missing. Aldi Nord has more than 300 charging stations in
Germany, and I couldn't find a single one in any of the feeds.

But Aldi does publish its price, in a press release. So somebody has to type it in. That's how part three came to
be: [stromspur-prices](https://github.com/pmoscode/stromspur-prices), a public repository with a few YAML files.

```yaml
- applies_to:
    operator: aldi-nord
    current: dc
    power_kw:
      max: 100
  charges:
    - type: energy
      amount: 0.42
      unit: EUR/kWh
```

The server picks up changes every few hours. If a file contains an error, it rejects the whole update and keeps the last
good version. Prices from there are marked as "observed", with source and date, so nobody confuses them with official
data.

So far there is exactly one provider in it. Guess which one. If you know a price that's missing on the map, pull
requests are very welcome. The README explains the format. And if you run the server yourself one day, its web map has a
button that copies a filled-in template for any station.

## Did I do this alone?

No. As with [Wildwechsel]({{< ref "/post/2026/wildwechsel" >}}), I worked with Claude Code on this. The wishes, the
decisions and the complaining were my part.

## Where it stands

The app isn't in the App Store yet, but I use it myself via TestFlight. The price features are brand new. The server runs on a small VPS, only for me at the moment. It's prepared for open source under the AGPL, so that
anyone can host their own. That's also why the app has no default server: you enter the address yourself.

What's missing is the occupancy, meaning whether a charger is free right now. The data exists, but that's a topic for
another long evening.

Was it worth it, just to avoid a cut-off time in a list? Economically, certainly not. I could have charged the car many
times for that. But now I know exactly what it would have cost.
