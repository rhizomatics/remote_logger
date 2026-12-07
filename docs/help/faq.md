---
icon: material/frequently-asked-questions
tags:
  - faq
  - support
  - help
title: Frequently Asked Questions
description: Answers to support queries
---
# Frequently Asked Questions

## Why can't I see logs from Remote Logger itself?

Remote Logger leaves out its own log records from processing to prevent loops (a log line triggers an issue in remote logger which triggers a log line and so on down the well). Instead there are [diagnostic entities and actions](./diagnostics.md) to indicate health.
