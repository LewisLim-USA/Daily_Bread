# Christian Discernment Alarm

This is an integrated Python desktop prototype that combines:
- a focus timer / alarm
- daily Bible verse and prayer prompts
- a discernment engine for deciding whether a task must be done today, should be reduced, or can be postponed
- a bad-mood Christian fallback mode
- daily intention and evening reflection logging

## Run

```bash
python christian_discernment_alarm_app.py
```

## Why this is integrated instead of standalone

This works better inside the alarm/timer app because the guidance needs to appear:
- at startup
- before work blocks
- when the timer completes
- on low-mood days

A separate app would make it easier to ignore and would duplicate your workflow.

## Built now

- Daily verse display
- Prayer prompts
- Daily intention saving
- Focus timer with test alarm
- Faithful minimum mode for bad days
- Discernment form with reasoning output
- Plan buckets:
  - Must do today
  - Reduced version today
  - Can postpone
- Reflection + session log
- JSON persistence in the script folder

## Not built yet

- System tray integration
- Windows startup registration
- Charger/power-event trigger logic
- GPT API integration for richer explanations
- Packaging into `.exe`

## Suggested next upgrades

1. Add Windows startup registration.
2. Add system tray support.
3. Add charger detection on Windows.
4. Add optional ChatGPT API reasoning for more nuanced explanations.
5. Package with PyInstaller.
