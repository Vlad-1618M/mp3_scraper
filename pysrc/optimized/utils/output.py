#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""Console output utilities."""

try:
    from rich.console import Console
    RICH_AVAILABLE = True
except ImportError:
    RICH_AVAILABLE = False
    Console = None


class OutputHelper:
    """Handle console output with or without rich."""
    
    def __init__(self):
        self.console = Console() if RICH_AVAILABLE else None
    
    def print(self, text: str, style: str = ""):
        if self.console:
            self.console.print(text, style=style)
        else:
            print(text)
    
    def error(self, text: str):
        if self.console:
            self.console.print(f"[red]ERROR:[/red]\t{text}")
        else:
            print(f"ERROR:\t{text}")
    
    def success(self, text: str):
        """Print success message."""
        if self.console:
            self.console.print(f"\t[green]{text}[/green]")
        else:
            print(f"\t --> {text}")
    
    def info(self, text: str):
        """Print info message."""
        if self.console:
            self.console.print(f"[cyan]JOB:[/cyan] {text}")
        else:
            print(f"JOB: {text}")
    
    def warning(self, text: str):
        """Print warning message."""
        if self.console:
            self.console.print(f"[yellow]WARNING:[/yellow] {text}")
        else:
            print(f"\tWARNING:\t{text}")
