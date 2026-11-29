# Expense Tracker CLI

A small, dependency-free command-line tool to track your personal expenses.
Data is stored locally in a JSON file, so it is private and easy to back up.

## Install (dev)

```bash
pip install -e .
```

## Usage

```bash
# Add an expense
expense add 12.50 "Lunch" --category food

# List all expenses
expense list

# Show total spent
expense total
```

## Why

Tracking day-to-day spending is a common problem and most existing tools are
overkill or cloud-bound. This is a minimal, local-first alternative.