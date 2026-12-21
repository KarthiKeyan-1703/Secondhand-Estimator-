class CurrencyService:
    """INR formatting and rough foreign-currency conversion helpers."""

    @staticmethod
    def format_inr(amount):
        """Format number as Indian Rupee string with commas."""
        if amount is None:
            return "₹0"
        try:
            val = float(amount)
            val_int = int(round(val))
            s = str(val_int)
            if len(s) <= 3:
                formatted = s
            else:
                last3 = s[-3:]
                other = s[:-3]
                groups = []
                while len(other) > 2:
                    groups.insert(0, other[-2:])
                    other = other[:-2]
                if other:
                    groups.insert(0, other)
                formatted = ",".join(groups) + "," + last3
            return f"₹{formatted}"
        except (ValueError, TypeError):
            return "₹0"

    @staticmethod
    def convert_to_inr(amount, source_currency="USD"):
        """Convert foreign currency amount to INR (approximate standard rates)."""
        rates = {
            "USD": 83.5,
            "EUR": 90.0,
            "GBP": 105.0,
            "CAD": 61.0,
            "AUD": 55.0,
            "INR": 1.0
        }
        multiplier = rates.get(source_currency.upper(), 83.5)
        try:
            return float(amount) * multiplier
        except (ValueError, TypeError):
            return 0.0
