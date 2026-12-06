#!/usr/bin/env python3
"""
Convert documents to Markdown with optional AI-enhanced image descriptions.

This script uses MarkItDown to convert office documents, PDFs, presentations,
and images to clean, structured Markdown for LLM workflows.
"""

import argparse
import os
import sys
from pathlib import Path
from markitdown import MarkItDown


# Predefined prompts for different use cases
PROMPTS = {
    'scientific': """
Analyze this scientific image or diagram. Provide:
1. Type of visualization (graph, chart, microscopy, diagram, etc.)
2. Key data points, trends, or patterns
3. Axes labels, legends, and scales
4. Notable features or findings
5. Scientific context and significance
Be precise, technical, and detailed.
    """.strip(),
    
    'presentation': """
Describe this presentation slide image. Include:
1. Main visual elements and their arrangement
2. Key points or messages conveyed
3. Data or information presented
4. Visual hierarchy and emphasis
Keep the description clear and informative.
    """.strip(),
    
    'general': """
Describe this image in detail. Include:
1. Main subjects and objects
2. Visual composition and layout
3. Text content (if any)
4. Notable details
5. Overall context and purpose
Be comprehensive and accurate.
    """.strip(),
    
    'data_viz': """
Analyze this data visualization. Provide:
1. Type of chart/graph (bar, line, scatter, pie, etc.)
2. Variables and axes
3. Data ranges and scales
4. Key patterns, trends, or outliers
5. Statistical insights
Focus on quantitative accuracy.
    """.strip(),
    
    'medical': """
Describe this medical image. Include:
1. Type of medical imaging (X-ray, MRI, CT, microscopy, etc.)
2. Anatomical structures visible
3. Notable findings or abnormalities
4. Image quality and contrast
5. Clinical relevance
Be professional and precise.
    """.strip()
}


def convert_document(
    input_file: Path,
    output_file: Path,
    enable_ai: bool = False,
    prompt_type: str = "general",
    custom_prompt: str = None
) -> bool:
    """
    Convert a file to Markdown with optional AI image descriptions.
    
    Args:
        input_file: Path to input file
        output_file: Path to output Markdown file
        enable_ai: Whether to enable AI image descriptions (requires GEMINI_API_KEY)
        prompt_type: Type of prompt to use
        custom_prompt: Custom prompt (overrides prompt_type)
        
    Returns:
        True if successful, False otherwise
    """
    try:
        llm_client = None
        llm_prompt = None
        
        if enable_ai:
            gemini_api_key = os.environ.get("GEMINI_API_KEY")
            if not gemini_api_key:
                print("Note: GEMINI_API_KEY not set. Falling back to standard document conversion without AI vision.")
            else:
                try:
                    from google import genai
                    llm_client = genai.Client(api_key=gemini_api_key)
                    llm_prompt = custom_prompt if custom_prompt else PROMPTS.get(prompt_type, PROMPTS['general'])
                except ImportError:
                    print("Note: google-genai package not installed. Converting without AI vision.")
        
        print(f"Converting: {input_file}")
        
        # Create MarkItDown instance
        if llm_client:
            md = MarkItDown(llm_client=llm_client, llm_prompt=llm_prompt)
        else:
            md = MarkItDown()
        
        # Convert file
        result = md.convert(str(input_file))
        
        # Create output with metadata
        content = f"# {result.title or input_file.stem}\n\n"
        content += f"**Source**: {input_file.name}\n"
        content += f"**Format**: {input_file.suffix}\n"
        if llm_client:
            content += f"**AI Vision**: Enabled ({prompt_type if not custom_prompt else 'custom'})\n\n"
        else:
            content += "**Conversion**: Standard MarkItDown\n\n"
        content += "---\n\n"
        content += result.text_content
        
        # Write output
        output_file.parent.mkdir(parents=True, exist_ok=True)
        output_file.write_text(content, encoding='utf-8')
        
        print(f"✓ Successfully converted to: {output_file}")
        return True
        
    except Exception as e:
        print(f"✗ Error: {str(e)}", file=sys.stderr)
        return False


def main():
    parser = argparse.ArgumentParser(
        description="Convert documents to Markdown using MarkItDown",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Convert a PDF document to Markdown
  python convert_with_ai.py paper.pdf output.md

  # Convert a PowerPoint deck
  python convert_with_ai.py slides.pptx slides.md

  # Convert with AI-enhanced scientific image descriptions (uses GEMINI_API_KEY)
  python convert_with_ai.py paper.pdf output.md --ai --prompt-type scientific
        """
    )
    
    parser.add_argument('input', type=Path, help='Input file to convert')
    parser.add_argument('output', type=Path, help='Output Markdown file')
    parser.add_argument(
        '--ai',
        action='store_true',
        help='Enable AI image descriptions (uses GEMINI_API_KEY)'
    )
    parser.add_argument(
        '--prompt-type', '-t',
        choices=list(PROMPTS.keys()),
        default='general',
        help='Type of AI prompt to use for image descriptions (default: general)'
    )
    parser.add_argument(
        '--custom-prompt', '-p',
        help='Custom prompt for image descriptions (overrides --prompt-type)'
    )
    parser.add_argument(
        '--list-prompts', '-l',
        action='store_true',
        help='List available prompt types and exit'
    )
    
    args = parser.parse_args()
    
    # List prompts and exit
    if args.list_prompts:
        print("Available prompt types:\n")
        for name, prompt in PROMPTS.items():
            print(f"[{name}]")
            print(prompt)
            print("\n" + "="*60 + "\n")
        sys.exit(0)
    
    # Validate input file
    if not args.input.exists():
        print(f"Error: Input file '{args.input}' does not exist")
        sys.exit(1)
    
    # Convert file
    success = convert_document(
        input_file=args.input,
        output_file=args.output,
        enable_ai=args.ai,
        prompt_type=args.prompt_type,
        custom_prompt=args.custom_prompt
    )
    
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
