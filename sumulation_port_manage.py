"""
Copied module version of the user's script for import.
This file is a direct copy of the original script `Sumulation port manage`
renamed to a valid Python module name so it can be imported.
"""

import random
import math
import os
import sys
from dataclasses import dataclass, field
from typing import Optional

# Try to use rich for pretty output, fall back to plain text
try:
	from rich.console import Console
	from rich.table import Table
	from rich.panel import Panel
	from rich.columns import Columns
	from rich import box
	from rich.text import Text
	RICH = True
	console = Console()
except ImportError:
	RICH = False
	class Console:
		def print(self, *args, **kwargs): print(*args)
	console = Console()

STARTING_CAPITAL = 50_000_000
MAX_STOCKS = 5
RESEARCH_MINS = 15
ALLOCATION_MINS = 6
RF = 0.0525
RM = 0.10
MARKET_RETURN = 0.105

@dataclass
class Stock:
	ticker: str
	name: str
	sector: str
	price: float
	ret_1y: float
	beta: float
	pe: Optional[float]
	pb: Optional[float]
	peg: Optional[float]
	ev_ebitda: Optional[float]
	de: Optional[float]
	roe: Optional[float]
	current_ratio: Optional[float]
	quick_ratio: Optional[float]
	dividend_yield: float
	interest_coverage: Optional[float]
	hist_returns: list
	description: str

	def capm_expected_return(self) -> float:
		return RF + self.beta * (RM - RF)

	def risk_signal(self) -> str:
		risks = []
		if self.beta and self.beta > 1.5:
			risks.append("HIGH BETA")
		if self.de and self.de > 2.0:
			risks.append("HIGH DEBT")
		if self.interest_coverage and self.interest_coverage < 2.0:
			risks.append("LOW INT. COVERAGE")
		if self.current_ratio and self.current_ratio < 0.8:
			risks.append("LIQUIDITY RISK")
		if not risks:
			return "LOW-MODERATE RISK"
		return " | ".join(risks)

@dataclass
class PortfolioEntry:
	stock: Stock
	weight_pct: float
	capm_input: float
	capital: float
	simulated_return: float = 0.0
	end_value: float = 0.0

@dataclass
class Portfolio:
	analyst_name: str
	team: str
	stocks: list = field(default_factory=list)
	total_return: float = 0.0
	end_value: float = 0.0
	beat_market: bool = False

# Minimal public API: STOCKS and helper functions can be imported

STOCKS = []

def capm(stock: Stock) -> float:
	return stock.capm_expected_return()

