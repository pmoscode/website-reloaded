---
title: "Who Watches My Servers?"
date: "2027-01-03"
author: "pmoscode"
description: "I used Netdata and Grafana Cloud to keep an eye on my servers. Both come from US companies, and I wanted an alternative. I didn't find one, so now there is SerMon."
tags: ["monitoring", "self-hosted", "homelab", "golang", "rust"]
categories: ["computer"]
image: "img/fleet.png"
---

If you run servers, you want to know how they're doing. Is the disk filling up? Is something eating the CPU? Is somebody
trying out passwords on SSH again?

Netdata and Grafana Cloud used to answer these questions for me. But both belong to US companies, and I wanted an alternative to that, preferably open source.

I looked around and didn't find one that suited me. You can probably guess what happened next.

<!--more-->

It's called **SerMon**, short for "server monitor". (Yes, I know what a sermon is. It does preach at you when your disk is
full, so it fits.)

![The fleet overview with nine servers, two of them critical](img/fleet.png "The fleet: whatever needs attention comes first")

*(All screenshots show simulated servers, not mine.)*

## Why this bothered me

Monitoring data looks boring, but it says a lot. Which machines exist, what runs on them, who logs in and from where,
which updates are missing. And if you collect logs too, pretty much everything else. I'd rather have that on my own
hardware.

So the list of wishes was short:

- It runs on my own server, and nothing leaves it unless I want it to.
- It's open source.
- It's smaller than the big ones. I have a homelab, not a data center.
- Installing it on a new machine is one command.

The web interface follows the first point too. It loads no fonts, scripts or icons from anywhere else. It would even
work without internet.

## How it works

A small agent runs on every machine. It's written in Rust, collects the values once per second and sends them to
the server. Always in that direction, so the monitored machines don't need an open port. If the connection drops, the
agent keeps the data on disk and delivers it later.

The server is written in Go and runs with Docker Compose. Metrics go into PostgreSQL with TimescaleDB, logs go into Loki.
And yes, Loki is made by Grafana Labs. But it's open source and runs on my machine, and that was the point.

![CPU, memory, network and disk charts of a single server](img/node.png "A single server")

Besides the usual charts there is a live view of the processes, like `top` in the browser, a log search, an overview of
pending package updates, and modules for things like nginx, PostgreSQL, Docker or the health of the disks. There are
also dashboards, including a kiosk mode for a screen on the wall.

It's made for small setups, up to about 50 machines. It's Linux only, and it doesn't try to replace everything Grafana
can do.

### Alerts

SerMon comes with 71 alert rules, so it's useful right after the installation. Messages go out by mail, ntfy, Telegram,
Slack and a few others.

![An SSH brute force alert with the attacking address and the user name that was tried](img/alerts.png "Somebody is trying out passwords")

It can also tell you that something is *unusual*, without a fixed limit. For that it compares a value with the same hour
of the week over the last four weeks. No AI, just statistics. The first attempt complained about a short nightly job,
every single night. Now, whatever happens regularly at that hour counts as normal.

## A program with root rights everywhere

Here's the uncomfortable part: if you put an agent on every machine, and that agent can install updates, you have built
a very nice target.

That's why security came first in this project. The agent runs without root. For the few things that need it, there is a
second, tiny program that only knows a fixed list of operations. It can't run arbitrary commands, no matter what the
server asks for, and each machine can refuse remote updates in a local file. This helper may have at most 1,800 lines of
code, and a script checks that. It currently has 1,797. I should probably not have any more ideas there.

Before version 1.0 there was also a penetration test against my own installation. It was done by Claude, so please
don't confuse it with an independent audit. It found nothing critical, but it did find a way to knock out an agent: if you
restored a virtual machine from a snapshot, the agent's numbering was suddenly behind what the server had already seen.
It then reconnected several times per second and got nowhere. That's fixed.

## What real life found

From the end of November, the release candidates ran in my homelab. That was worth it.

**The chatty switch.** SerMon kept warning me about dropped network packets on two machines. Nothing was actually lost.
My switch sends a small packet every three seconds to check for loops in the network. Linux doesn't know what to do
with it, throws it away and counts it as "dropped". On a machine with little traffic, that's enough to cross a limit in
percent. Now the rule also wants at least one dropped packet per second before it says anything.

**The backup server.** It only runs for a few hours at night and then switches itself off. So every morning there was an
alert: node offline. Correct, but not helpful. Now I can tell SerMon when a machine is supposed to show up. If it's
off the rest of the time, that's fine. If it *doesn't* show up in its time window, I get an alert. That's the one I
actually want.

And it's frugal. With two real machines, the server, PostgreSQL and Loki together needed about a tenth of a CPU core on
average and less than 1 GB of memory over almost a week. The agent takes about 13 MB.

## Claude Code and me

As with [Wildwechsel]({{< ref "/post/2026/wildwechsel" >}}) and [Stromspur]({{< ref "/post/2027/stromspur" >}}), I built
this together with Claude Code. And without it, SerMon wouldn't exist. Rust, Go, a web interface, installers for
several Linux distributions: that's a lot for one person.

What was different this time: the first commit contains no code at all. It contains a concept, a plan with numbered tasks
and the rules for working on it. Every bigger decision got its own short document with the options and the reasons. There
are 48 of them by now. That sounds like bureaucracy, but it helps a lot when your colleague starts every session with an
empty head.

The first commit is from November 18th, version 1.0 came out on December 11th.

There's one irony I don't want to hide: I replaced two US services with my own software and wrote it with the help of
a third one. The difference to me is that SerMon doesn't need Claude to run. If it disappeared tomorrow, my monitoring
would still be there.

## Try it

SerMon is on [GitHub](https://github.com/pmoscode/SerMon) under the AGPL. The current version is 1.2.0. You need a Linux
server with Docker, a domain name and a mail server. The
[installation guide](https://github.com/pmoscode/SerMon/blob/main/docs/admin/installation.md) is in German, like most of
the documentation, but the interface, its help texts and the user guide are also available in English.

It's a young project with one developer, so maybe don't start with the servers your company depends on. If
something breaks or is missing, open an issue.

Meanwhile, my servers are being watched. By something that lives right next to them.
