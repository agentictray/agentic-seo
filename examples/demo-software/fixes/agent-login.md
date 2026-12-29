# Agent login

Today: "Each workspace has one key. It has full access. Keys expire after 90 days. Enter the code we text you to renew it."

So every agent shares one key that can do everything, and every 90 days they all stop until a person types a code.

## Step 1: a key for each agent

A person creates it once in Settings. It has:
- a name, such as "Sales follow-up agent"
- scopes: `contacts:read`, `contacts:write`, `deals:read`, `deals:write`, `notes:read`, `notes:write`
- its own limit, inside the workspace limit
- an off switch that stops this agent only

Renewal: the agent swaps its key for a new one before day 90. No text message. Email the owner 14 days and 3 days before a key expires.

This also tells you which calls come from an agent, which the usage file needs.

## Step 2: later

An MCP server with OAuth, so a person clicks yes once. It needs `/.well-known/oauth-protected-resource`. You have neither today.
