#!/bin/bash

if [ -z "$GROQ_API_KEY" ]; then
    echo "Error: GROQ_API_KEY not set"
    echo "Set it with: export GROQ_API_KEY=your_key"
    exit 1
fi

python3 cli_demo.py
