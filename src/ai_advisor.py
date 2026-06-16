import google.generativeai as genai

def get_financial_advice(summary_df, api_key):
    """
    Sends the financial summary to Gemini and retrieves advice on reducing expenditure.
    """
    if not api_key:
        return "Please provide a valid Gemini API Key to get AI advice."
    
    try:
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel('gemini-2.0-flash')
        
        # Convert summary to a string representation
        summary_text = summary_df.to_string(index=False)
        
        prompt = f"""
        You are a financial advisor. I have analyzed my monthly expenses and here is the summary by category:
        
        {summary_text}
        
        Please analyze this data and provide:
        1. A brief observation of my spending habits.
        2. 3-5 concrete, actionable tips on how I can reduce my expenditure based on these specific categories.
        3. Identify any category that seems disproportionately high (if any).
        
        Keep the tone helpful and encouraging.
        """
        
        response = model.generate_content(prompt)
        return response.text
        
    except Exception as e:
        return f"Error getting AI advice: {e}"
