#!/usr/bin/env python3
"""
SEO Optimizer - Phase 2 YouTube Video Generator (Fixed Version)
Handles title optimization, description generation, and tag strategy.
Designed to handle missing dependencies gracefully.
"""

import os
import json
import logging
import re
import time
from typing import Dict, List, Optional, Union, Tuple
from dataclasses import dataclass
from pathlib import Path
from collections import Counter, defaultdict

# Try to import optional dependencies
try:
    import openai
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@dataclass
class SEOAnalysis:
    """Represents SEO analysis results."""
    score: float
    keyword_density: Dict[str, float]
    readability_score: float
    sentiment_score: float
    suggestions: List[str]

@dataclass
class VideoSEO:
    """Represents complete SEO optimization for a video."""
    title: str
    description: str
    tags: List[str]
    hashtags: List[str]
    chapters: List[Dict]
    analysis: SEOAnalysis
    metadata: Dict

class SEOOptimizer:
    """Advanced SEO optimization system for YouTube videos."""

    def __init__(self, config_path: str = None):
        """Initialize the SEO optimizer with configuration."""
        self.config_path = config_path or "E:/youtube-video-generator/config/phase2-config.json"
        self.load_config()

        # Set up paths
        self.data_path = Path("E:/youtube-video-generator/assets/seo-data")
        self.output_path = Path("E:/youtube-video-generator/output/seo")

        # Create directories
        self.data_path.mkdir(parents=True, exist_ok=True)
        self.output_path.mkdir(parents=True, exist_ok=True)

        # Load SEO data
        self.load_seo_data()

        # Initialize OpenAI if available
        self.openai_client = self._init_openai()

        logger.info("SEO optimizer initialized")

    def load_config(self) -> None:
        """Load configuration from JSON file."""
        try:
            with open(self.config_path, 'r') as f:
                self.config = json.load(f)
            self.seo_config = self.config.get('seo_optimization', self._get_default_seo_config())
            logger.info("SEO configuration loaded successfully")
        except Exception as e:
            logger.error(f"Failed to load configuration: {e}")
            self.seo_config = self._get_default_seo_config()
            logger.info("Using default SEO configuration")

    def _get_default_seo_config(self) -> Dict:
        """Get default SEO configuration."""
        return {
            "title_length": {"min": 30, "max": 60},
            "description_length": {"min": 1000, "max": 5000},
            "max_tags": 25,
            "hashtag_count": 15,
            "chapter_interval": 300
        }

    def _init_openai(self):
        """Initialize OpenAI client."""
        try:
            if not OPENAI_AVAILABLE:
                logger.warning("OpenAI library not available, using rule-based optimization")
                return None

            api_key = os.getenv('OPENAI_API_KEY')
            if not api_key:
                logger.warning("OPENAI_API_KEY not found, using rule-based optimization")
                return None

            return openai.OpenAI(api_key=api_key)

        except Exception as e:
            logger.error(f"Failed to initialize OpenAI client: {e}")
            return None

    def load_seo_data(self) -> None:
        """Load SEO keyword data and trending topics."""
        try:
            # Load trending keywords
            trending_path = self.data_path / "trending-keywords.json"
            if trending_path.exists():
                with open(trending_path, 'r') as f:
                    self.trending_keywords = json.load(f)
            else:
                self.trending_keywords = self._get_default_trending_keywords()

            # Load keyword difficulty scores
            difficulty_path = self.data_path / "keyword-difficulty.json"
            if difficulty_path.exists():
                with open(difficulty_path, 'r') as f:
                    self.keyword_difficulty = json.load(f)
            else:
                self.keyword_difficulty = self._get_default_keyword_difficulty()

            # Load competitor analysis
            competitor_path = self.data_path / "competitor-analysis.json"
            if competitor_path.exists():
                with open(competitor_path, 'r') as f:
                    self.competitor_data = json.load(f)
            else:
                self.competitor_data = self._get_default_competitor_data()

            logger.info("SEO data loaded successfully")

        except Exception as e:
            logger.error(f"Failed to load SEO data: {e}")
            self.trending_keywords = self._get_default_trending_keywords()
            self.keyword_difficulty = self._get_default_keyword_difficulty()
            self.competitor_data = self._get_default_competitor_data()

    def _get_default_trending_keywords(self) -> Dict[str, List[str]]:
        """Get default trending keywords by category."""
        return {
            "technology": ["AI", "machine learning", "blockchain", "cybersecurity", "programming"],
            "business": ["entrepreneurship", "marketing", "investing", "startup", "productivity"],
            "education": ["online learning", "tutorial", "course", "study tips", "academic"],
            "entertainment": ["gaming", "music", "movies", "comedy", "viral"],
            "lifestyle": ["fitness", "health", "travel", "cooking", "fashion"]
        }

    def _get_default_keyword_difficulty(self) -> Dict[str, float]:
        """Get default keyword difficulty scores (0-100)."""
        return {
            "AI": 85,
            "machine learning": 75,
            "tutorial": 65,
            "how to": 45,
            "guide": 55,
            "tips": 40,
            "beginner": 35,
            "advanced": 70
        }

    def _get_default_competitor_data(self) -> Dict:
        """Get default competitor analysis data."""
        return {
            "top_performing_titles": [
                "Complete Guide to [Topic]",
                "[Topic] for Beginners",
                "10 [Topic] Tips You Need to Know",
                "How to [Topic] in 2024",
                "The Ultimate [Topic] Tutorial"
            ],
            "popular_tags": ["tutorial", "guide", "tips", "how to", "learn", "beginner"],
            "description_patterns": [
                "Timestamps:",
                "🎓 FREE COURSE:",
                "📚 RESOURCES:",
                "🔔 SUBSCRIBE:",
                "💬 COMMENTS:"
            ]
        }

    def generate_ctr_optimized_title(self, base_title: str, keywords: List[str],
                                   target_audience: str = None) -> str:
        """Generate a click-through rate optimized title."""
        try:
            # Title optimization patterns
            patterns = [
                "{title} - {year}",
                "How to {title}",
                "{title} for {audience}",
                "Complete {title} Guide",
                "{title} Tutorial",
                "{number} {title} Tips",
                "The Ultimate {title}",
                "{title} Explained",
                "{title} in {time}",
                "Master {title} in {time}"
            ]

            # Clean base title
            clean_title = base_title.strip().title()

            # Select best pattern based on keywords and audience
            if self.openai_client:
                return self._generate_ai_title(clean_title, keywords, target_audience)
            else:
                return self._generate_rule_based_title(clean_title, keywords, target_audience, patterns)

        except Exception as e:
            logger.error(f"Error generating CTR optimized title: {e}")
            return base_title[:60]  # Fallback to trimmed original

    def _generate_ai_title(self, title: str, keywords: List[str], audience: str = None) -> str:
        """Generate title using AI (if available)."""
        try:
            prompt = f"""
            Generate an optimized YouTube title for a video with the following details:

            Base Title: {title}
            Keywords: {', '.join(keywords)}
            Target Audience: {audience or 'General'}

            Requirements:
            - 30-60 characters long
            - Include at least one primary keyword
            - Create curiosity and urgency
            - Use power words (ultimate, complete, guide, tutorial)
            - Start with attention-grabbing phrase

            Return only the optimized title, no explanation.
            """

            response = self.openai_client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=100,
                temperature=0.7
            )

            ai_title = response.choices[0].message.content.strip()

            # Ensure length constraints
            if len(ai_title) > 60:
                ai_title = ai_title[:57] + "..."

            return ai_title

        except Exception as e:
            logger.error(f"AI title generation failed: {e}")
            return self._generate_rule_based_title(title, keywords, audience, [])

    def _generate_rule_based_title(self, title: str, keywords: List[str], audience: str = None,
                                 patterns: List[str] = None) -> str:
        """Generate title using rule-based optimization."""
        try:
            if not patterns:
                patterns = ["Complete {title} Guide"]

            # Add year for freshness
            current_year = time.strftime("%Y")

            # Select pattern
            pattern = patterns[0]  # Use first pattern as default

            # Try to incorporate keywords
            if keywords:
                primary_keyword = keywords[0].lower()
                if primary_keyword not in title.lower():
                    # Add keyword if not present
                    title = f"{title} ({primary_keyword.title()})"

            # Add audience if specified
            if audience:
                pattern = f"{{title}} for {audience}"

            # Build final title
            optimized_title = pattern.format(
                title=title,
                year=current_year,
                number="10",
                time="10 minutes",
                audience=audience or "Beginners"
            )

            # Ensure length constraints
            if len(optimized_title) > 60:
                optimized_title = optimized_title[:57] + "..."

            return optimized_title

        except Exception as e:
            logger.error(f"Rule-based title generation failed: {e}")
            return title[:60]

    def generate_comprehensive_description(self, title: str, content_summary: str,
                                         keywords: List[str], chapters: List[Dict] = None) -> str:
        """Generate a comprehensive YouTube description."""
        try:
            description_parts = []

            # Hook/Introduction
            hook = self._generate_hook(title, content_summary)
            description_parts.append(hook)

            # Main content
            main_content = self._generate_main_content(content_summary, keywords)
            description_parts.append(main_content)

            # Timestamps/Chapters
            if chapters:
                timestamps = self._generate_timestamps(chapters)
                description_parts.append(timestamps)

            # Call to action and resources
            cta = self._generate_call_to_action()
            description_parts.append(cta)

            # Hashtags
            hashtags = self._generate_hashtags(keywords)
            description_parts.append(hashtags)

            # Combine all parts
            full_description = "\n\n".join(description_parts)

            # Ensure length constraints
            max_length = self.seo_config["description_length"]["max"]
            min_length = self.seo_config["description_length"]["min"]

            if len(full_description) > max_length:
                # Truncate intelligently
                full_description = full_description[:max_length-3] + "..."
            elif len(full_description) < min_length:
                # Add additional content
                additional_content = self._generate_additional_content(keywords)
                full_description += "\n\n" + additional_content

            return full_description

        except Exception as e:
            logger.error(f"Error generating comprehensive description: {e}")
            return content_summary[:1000]  # Fallback to basic summary

    def _generate_hook(self, title: str, content_summary: str) -> str:
        """Generate engaging hook for description."""
        try:
            hooks = [
                f"In this comprehensive guide, we'll explore {title.lower()} from A to Z.",
                f"Want to master {title.lower()}? You're in the right place!",
                f"This is the complete {title.lower()} tutorial you've been looking for.",
                f"Learn everything you need to know about {title.lower()} in this detailed video.",
                f"Today we're diving deep into {title.lower()} with practical examples."
            ]

            return hooks[0]  # Use first hook as default

        except Exception as e:
            logger.error(f"Error generating hook: {e}")
            return f"In this video, we'll cover {title.lower()}."

    def _generate_main_content(self, content_summary: str, keywords: List[str]) -> str:
        """Generate main content section."""
        try:
            # Enhance summary with keywords
            enhanced_summary = content_summary

            # Add keyword-rich sentences
            for keyword in keywords[:5]:
                if keyword.lower() not in enhanced_summary.lower():
                    enhanced_summary += f" We'll also discuss important aspects of {keyword.lower()}."

            # Add value proposition
            value_add = [
                "What you'll learn:",
                "• Step-by-step instructions",
                "• Best practices and tips",
                "• Common mistakes to avoid",
                "• Real-world examples",
                "• Resources for further learning"
            ]

            return enhanced_summary + "\n\n" + "\n".join(value_add)

        except Exception as e:
            logger.error(f"Error generating main content: {e}")
            return content_summary

    def _generate_timestamps(self, chapters: List[Dict]) -> str:
        """Generate timestamps for chapters."""
        try:
            if not chapters:
                return ""

            timestamps = ["🕐 Timestamps:"]
            for i, chapter in enumerate(chapters):
                title = chapter.get('title', f'Chapter {i+1}')
                time_str = chapter.get('timestamp', f"{i*5:02d}:00")
                timestamps.append(f"{time_str} - {title}")

            return "\n".join(timestamps)

        except Exception as e:
            logger.error(f"Error generating timestamps: {e}")
            return "🕐 Timestamps:\n00:00 - Introduction"

    def _generate_call_to_action(self) -> str:
        """Generate call to action section."""
        try:
            cta_text = """
🔔 SUBSCRIBE for more content like this!
💬 COMMENT with your questions and thoughts
👍 LIKE this video if you found it helpful
📤 SHARE with someone who needs this information

📚 RESOURCES:
• Download our free cheat sheet
• Join our community
• Follow us on social media

🎓 WANT TO LEARN MORE?
Check out our complete course library and master these skills!
            """.strip()

            return cta_text

        except Exception as e:
            logger.error(f"Error generating call to action: {e}")
            return "🔔 Subscribe for more content!\n💬 Comment below with questions!"

    def _generate_hashtags(self, keywords: List[str]) -> str:
        """Generate relevant hashtags."""
        try:
            hashtag_count = self.seo_config["hashtag_count"]
            hashtags = []

            # Add primary keywords
            for keyword in keywords[:hashtag_count//2]:
                hashtag = "#" + keyword.replace(" ", "").replace("-", "").lower()
                hashtags.append(hashtag)

            # Add trending hashtags
            trending_hashtags = ["tutorial", "guide", "tips", "howto", "learnonyoutube", "education"]
            hashtags.extend([f"#{tag}" for tag in trending_hashtags[:hashtag_count//2]])

            return " ".join(hashtags[:hashtag_count])

        except Exception as e:
            logger.error(f"Error generating hashtags: {e}")
            return "#tutorial #guide #tips"

    def _generate_additional_content(self, keywords: List[str]) -> str:
        """Generate additional content to meet length requirements."""
        try:
            additional = [
                "🔍 RELATED TOPICS:",
                "• Advanced techniques and strategies",
                "• Industry best practices",
                "• Troubleshooting common issues"
            ]

            for keyword in keywords[:3]:
                additional.append(f"• More {keyword.lower()} tutorials and guides")

            return "\n".join(additional)

        except Exception as e:
            logger.error(f"Error generating additional content: {e}")
            return "🔍 Check out our other videos for more content!"

    def generate_optimized_tags(self, keywords: List[str], title: str,
                              content_summary: str) -> List[str]:
        """Generate optimized tags for YouTube."""
        try:
            max_tags = self.seo_config["max_tags"]
            tags = []

            # Add title words as tags
            title_words = re.findall(r'\b\w+\b', title.lower())
            tags.extend([word for word in title_words if len(word) > 3][:5])

            # Add primary keywords
            tags.extend([keyword.lower() for keyword in keywords[:10]])

            # Add content-derived keywords
            content_words = re.findall(r'\b\w+\b', content_summary.lower())
            word_freq = Counter(content_words)
            content_keywords = [word for word, freq in word_freq.most_common(10)
                              if len(word) > 4 and word not in tags]
            tags.extend(content_keywords)

            # Add popular SEO tags
            popular_tags = self.competitor_data.get("popular_tags", [])
            tags.extend(popular_tags[:5])

            # Add "how to" variations
            for keyword in keywords[:3]:
                tags.append(f"how to {keyword.lower()}")
                tags.append(f"{keyword.lower()} tutorial")
                tags.append(f"{keyword.lower()} guide")

            # Remove duplicates and limit
            unique_tags = list(set(tags))
            return unique_tags[:max_tags]

        except Exception as e:
            logger.error(f"Error generating optimized tags: {e}")
            return keywords[:max_tags]  # Fallback to original keywords

    def analyze_seo_score(self, title: str, description: str, tags: List[str]) -> SEOAnalysis:
        """Analyze SEO score for the content."""
        try:
            score = 0.0
            suggestions = []

            # Title analysis
            title_length = len(title)
            if self.seo_config["title_length"]["min"] <= title_length <= self.seo_config["title_length"]["max"]:
                score += 20
            else:
                suggestions.append("Title length should be between 30-60 characters")

            # Description analysis
            desc_length = len(description)
            if desc_length >= self.seo_config["description_length"]["min"]:
                score += 20
            else:
                suggestions.append("Description should be at least 1000 characters")

            # Keyword density analysis
            all_text = f"{title} {description} {' '.join(tags)}".lower()
            keyword_density = {}
            for tag in tags[:10]:
                count = all_text.count(tag.lower())
                density = (count / len(all_text.split())) * 100
                keyword_density[tag] = density
                if 1 <= density <= 3:  # Optimal density
                    score += 2

            # Tag count analysis
            if len(tags) >= 10:
                score += 15
            else:
                suggestions.append("Use at least 10 tags for better visibility")

            # Readability score (simplified)
            avg_sentence_length = len(description.split()) / (description.count('.') + 1)
            readability_score = max(0, 100 - (avg_sentence_length - 15) * 2)
            if readability_score > 60:
                score += 15

            # Sentiment score (simplified)
            positive_words = ["good", "great", "excellent", "amazing", "helpful", "useful", "comprehensive"]
            sentiment_count = sum(description.lower().count(word) for word in positive_words)
            sentiment_score = min(100, sentiment_count * 10)
            if sentiment_score > 30:
                score += 10

            # Structure analysis
            if "timestamps:" in description.lower() or "🕐" in description:
                score += 10
            if "subscribe" in description.lower() or "🔔" in description:
                score += 10

            return SEOAnalysis(
                score=min(100, score),
                keyword_density=keyword_density,
                readability_score=readability_score,
                sentiment_score=sentiment_score,
                suggestions=suggestions
            )

        except Exception as e:
            logger.error(f"Error analyzing SEO score: {e}")
            return SEOAnalysis(
                score=0.0,
                keyword_density={},
                readability_score=0.0,
                sentiment_score=0.0,
                suggestions=["Analysis failed"]
            )

    def optimize_video_seo(self, video_data: Dict) -> VideoSEO:
        """Perform complete SEO optimization for a video."""
        try:
            title = video_data.get('title', '')
            content = video_data.get('content', '')
            keywords = video_data.get('keywords', [])
            chapters = video_data.get('chapters', [])
            audience = video_data.get('target_audience', '')

            # Generate optimized components
            optimized_title = self.generate_ctr_optimized_title(title, keywords, audience)
            optimized_description = self.generate_comprehensive_description(
                optimized_title, content, keywords, chapters
            )
            optimized_tags = self.generate_optimized_tags(keywords, optimized_title, content)
            hashtags = [tag.replace("#", "") for tag in self._generate_hashtags(keywords).split() if tag.startswith("#")]

            # Analyze SEO
            analysis = self.analyze_seo_score(optimized_title, optimized_description, optimized_tags)

            # Generate metadata
            metadata = {
                "optimization_timestamp": time.strftime('%Y-%m-%d %H:%M:%S'),
                "original_title": title,
                "title_improvements": len(optimized_title) != len(title),
                "keyword_count": len(keywords),
                "estimated_ctr_boost": min(50, analysis.score / 2),
                "difficulty_score": sum(self.keyword_difficulty.get(k.lower(), 50) for k in keywords[:5]) / 5
            }

            video_seo = VideoSEO(
                title=optimized_title,
                description=optimized_description,
                tags=optimized_tags,
                hashtags=hashtags,
                chapters=chapters,
                analysis=analysis,
                metadata=metadata
            )

            logger.info(f"SEO optimization completed with score: {analysis.score:.1f}")
            return video_seo

        except Exception as e:
            logger.error(f"Error in SEO optimization: {e}")
            # Return basic optimization
            return VideoSEO(
                title=video_data.get('title', '')[:60],
                description=video_data.get('content', '')[:1000],
                tags=video_data.get('keywords', [])[:25],
                hashtags=["tutorial", "guide"],
                chapters=video_data.get('chapters', []),
                analysis=SEOAnalysis(
                    score=0.0,
                    keyword_density={},
                    readability_score=0.0,
                    sentiment_score=0.0,
                    suggestions=["Optimization failed"]
                ),
                metadata={"error": str(e)}
            )

def main():
    """Main function for testing the SEO optimizer."""
    try:
        optimizer = SEOOptimizer()

        print("SEO optimizer initialized successfully")
        print(f"OpenAI available: {OPENAI_AVAILABLE}")
        print(f"Trending keywords: {list(optimizer.trending_keywords.keys())}")

        # Test SEO optimization
        video_data = {
            'title': 'Complete Machine Learning Guide',
            'content': 'This comprehensive video covers machine learning from basics to advanced topics...',
            'keywords': ['machine learning', 'AI', 'tutorial', 'programming', 'data science', 'neural networks'],
            'target_audience': 'beginners',
            'chapters': [
                {'title': 'Introduction', 'timestamp': '00:00'},
                {'title': 'What is ML?', 'timestamp': '02:30'},
                {'title': 'Types of ML', 'timestamp': '08:15'}
            ]
        }

        # Optimize SEO
        video_seo = optimizer.optimize_video_seo(video_data)

        print(f"\nOptimized Title: {video_seo.title}")
        print(f"Title Length: {len(video_seo.title)} characters")
        print(f"Description Length: {len(video_seo.description)} characters")
        print(f"Tags Count: {len(video_seo.tags)}")
        print(f"Hashtags: {len(video_seo.hashtags)}")
        print(f"SEO Score: {video_seo.analysis.score:.1f}")
        print(f"Keyword Density: {list(video_seo.analysis.keyword_density.items())[:3]}")

        print(f"\nTop Tags: {video_seo.tags[:10]}")
        print(f"Top Hashtags: {video_seo.hashtags[:5]}")

        if video_seo.analysis.suggestions:
            print(f"\nSEO Suggestions:")
            for suggestion in video_seo.analysis.suggestions:
                print(f"- {suggestion}")

    except Exception as e:
        logger.error(f"Error in main: {e}")
        print(f"Error: {e}")

if __name__ == "__main__":
    main()