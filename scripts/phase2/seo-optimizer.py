#!/usr/bin/env python3
"""
SEO Optimizer - Phase 2 YouTube Video Generator
Handles advanced SEO optimization for YouTube videos including titles, descriptions, tags, and metadata.
"""

import os
import json
import logging
import requests
import re
from typing import Dict, List, Optional, Union, Tuple
from dataclasses import dataclass
from pathlib import Path
from collections import Counter
import time
import hashlib

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@dataclass
class SEOAnalysis:
    """Represents SEO analysis results."""
    title_score: float
    description_score: float
    tags_score: float
    overall_score: float
    recommendations: List[str]
    keyword_density: Dict[str, float]
    readability_score: float

@dataclass
class SEOContent:
    """Represents optimized SEO content."""
    title: str
    description: str
    tags: List[str]
    hashtags: List[str]
    chapters: List[Dict]
    end_screen_videos: List[str]
    metadata: Dict

class SEOOptimizer:
    """Advanced SEO optimization for YouTube videos."""

    def __init__(self, config_path: str = None):
        """Initialize the SEO optimizer."""
        self.config_path = config_path or "E:/youtube-video-generator/config/phase2-config.json"
        self.load_config()

        # Set up paths
        self.data_path = Path("E:/youtube-video-generator/assets/seo-data")
        self.data_path.mkdir(parents=True, exist_ok=True)

        # Load keyword data
        self.load_keyword_data()

        # Initialize Claude client for content optimization
        self.claude_api_key = os.getenv('ANTHROPIC_API_KEY')
        if not self.claude_api_key:
            logger.warning("ANTHROPIC_API_KEY not found, AI optimization will be limited")

        logger.info("SEO optimizer initialized")

    def load_config(self) -> None:
        """Load configuration from JSON file."""
        try:
            with open(self.config_path, 'r') as f:
                self.config = json.load(f)
            self.seo_config = self.config['seo_optimization']
            logger.info("SEO configuration loaded successfully")
        except Exception as e:
            logger.error(f"Failed to load configuration: {e}")
            raise

    def load_keyword_data(self) -> None:
        """Load keyword data and trend information."""
        try:
            # Create placeholder keyword data (in production, this would come from API sources)
            self.keyword_data = {
                'high_value_keywords': [
                    'tutorial', 'guide', 'how to', 'explained', 'beginner',
                    'advanced', 'tips', 'tricks', 'step by step', 'complete'
                ],
                'trending_keywords': {
                    'technology': ['AI', 'machine learning', 'automation', 'blockchain'],
                    'business': ['productivity', 'growth', 'strategy', 'marketing'],
                    'education': ['learning', 'skills', 'certification', 'course']
                },
                'youtube_tags': [
                    'youtube', 'video', 'tutorial', 'educational', 'learning',
                    'guide', 'howto', 'tips', 'tricks', 'stepbystep'
                ]
            }
            logger.info("Keyword data loaded successfully")
        except Exception as e:
            logger.error(f"Failed to load keyword data: {e}")
            self.keyword_data = {}

    def generate_ctr_optimized_title(self, video_title: str, video_topic: str,
                                   target_audience: str, duration_minutes: int) -> str:
        """Generate a CTR-optimized title."""
        try:
            logger.info("Generating CTR-optimized title")

            # CTR optimization patterns
            ctr_patterns = [
                "{title}: Complete {time} Guide",
                "How to {title} | {time} Tutorial",
                "{title} for {audience} (Full Course)",
                "{title}: The Ultimate Guide ({time})",
                "Master {title} | Beginner to Advanced",
                "{title} Explained in {time} Minutes",
                "The Complete {title} Tutorial | {year}",
                "{title}: Step-by-Step Guide for {audience}"
            ]

            # Select pattern based on content type
            if 'tutorial' in video_topic.lower() or 'how to' in video_title.lower():
                pattern = ctr_patterns[1]  # How to pattern
            elif 'complete' in video_title.lower() or 'full' in video_title.lower():
                pattern = ctr_patterns[0]  # Complete guide pattern
            else:
                pattern = ctr_patterns[4]  # Master pattern

            # Format the title
            optimized_title = pattern.format(
                title=video_title.strip(),
                time=duration_minutes,
                audience=target_audience,
                year=time.strftime('%Y')
            )

            # Ensure within YouTube limits (60 characters for optimal display)
            if len(optimized_title) > self.seo_config['title_length']['max']:
                optimized_title = optimized_title[:self.seo_config['title_length']['max']-3] + "..."

            if len(optimized_title) < self.seo_config['title_length']['min']:
                # Add high-value keywords if too short
                high_value_keywords = [kw for kw in self.keyword_data.get('high_value_keywords', [])
                                     if kw not in optimized_title.lower()]
                if high_value_keywords:
                    optimized_title += f" | {high_value_keywords[0].title()}"

            logger.info(f"Generated optimized title: {optimized_title}")
            return optimized_title

        except Exception as e:
            logger.error(f"Error generating optimized title: {e}")
            return video_title

    def generate_comprehensive_description(self, video_title: str, video_topic: str,
                                         script_content: str, chapters: List[Dict],
                                         target_audience: str) -> str:
        """Generate a comprehensive, SEO-optimized description."""
        try:
            logger.info("Generating comprehensive description")

            # Description structure
            description_parts = []

            # Hook/Intro (2-3 sentences)
            hook = self._generate_description_hook(video_title, video_topic, target_audience)
            description_parts.append(hook)

            # Video overview
            overview = self._generate_video_overview(video_title, video_topic)
            description_parts.append(overview)

            # What viewers will learn
            learning_points = self._extract_learning_points(script_content)
            if learning_points:
                description_parts.append("In this video, you'll learn:")
                for point in learning_points[:5]:  # Top 5 points
                    description_parts.append(f"• {point}")
                description_parts.append("")

            # Chapter timestamps
            if chapters:
                description_parts.append("CHAPTERS:")
                for chapter in chapters:
                    description_parts.append(f"{chapter['timestamp']} - {chapter['title']}")
                description_parts.append("")

            # Detailed content summary
            summary = self._generate_content_summary(script_content)
            description_parts.append(summary)

            # Call to action
            cta = self._generate_call_to_action(video_topic)
            description_parts.append(cta)

            # SEO keywords and tags section
            seo_section = self._generate_seo_section(video_title, video_topic)
            description_parts.append(seo_section)

            # Social media links (template)
            social_section = """🔗 CONNECT WITH US:
• Website: https://yourwebsite.com
• Twitter: https://twitter.com/yourchannel
• LinkedIn: https://linkedin.com/in/yourprofile
• Instagram: https://instagram.com/yourchannel

#YouTubeSEO #VideoMarketing"""
            description_parts.append(social_section)

            # Join all parts
            full_description = '\n\n'.join(description_parts)

            # Ensure within YouTube limits
            if len(full_description) > self.seo_config['description_length']['max']:
                # Truncate while preserving structure
                full_description = full_description[:self.seo_config['description_length']['max']-50] + "..."
            elif len(full_description) < self.seo_config['description_length']['min']:
                # Add more content if too short
                additional_content = self._generate_additional_content(video_topic)
                full_description += '\n\n' + additional_content

            logger.info(f"Generated description ({len(full_description)} characters)")
            return full_description

        except Exception as e:
            logger.error(f"Error generating description: {e}")
            return f"A comprehensive guide to {video_topic}. Learn everything you need to know about this important topic."

    def _generate_description_hook(self, video_title: str, video_topic: str, target_audience: str) -> str:
        """Generate an engaging hook for the description."""
        hooks = [
            f"Discover the secrets to mastering {video_topic} in this comprehensive guide designed specifically for {target_audience}.",
            f"Looking to understand {video_topic}? This complete tutorial breaks down everything you need to know in simple, easy-to-follow steps.",
            f"Whether you're a beginner or experienced professional, this {video_topic} guide will transform your understanding and skills.",
            f"Unlock the full potential of {video_topic} with our expert-led tutorial featuring practical examples and real-world applications."
        ]
        return hooks[0]  # In production, would select based on content analysis

    def _generate_video_overview(self, video_title: str, video_topic: str) -> str:
        """Generate overview section."""
        return f"{video_title} is an in-depth exploration of {video_topic}, covering fundamental concepts, practical applications, and advanced techniques."

    def _extract_learning_points(self, script_content: str) -> List[str]:
        """Extract key learning points from script."""
        # Look for patterns like "you will learn", "we'll cover", etc.
        learning_patterns = [
            r'you will learn ([^.]+)',
            r'we\'ll cover ([^.]+)',
            r'you\'ll understand ([^.]+)',
            r'discover ([^.]+)',
            r'master ([^.]+)'
        ]

        learning_points = []
        for pattern in learning_patterns:
            matches = re.findall(pattern, script_content.lower())
            for match in matches:
                # Clean and format the match
                point = match.strip().capitalize()
                if len(point) > 10 and len(point) < 100:
                    learning_points.append(point)

        return list(set(learning_points))  # Remove duplicates

    def _generate_content_summary(self, script_content: str) -> str:
        """Generate content summary."""
        # Take first 500 characters of script and create a summary
        summary_text = script_content[:500].replace('\n', ' ').strip()
        return f"This video provides a comprehensive overview covering key aspects, practical tips, and expert insights on the subject. We explore various techniques and approaches that will help you gain a deeper understanding and practical skills."

    def _generate_call_to_action(self, video_topic: str) -> str:
        """Generate call to action."""
        return f"""👉 Don't forget to LIKE this video if you found it helpful!
👉 SUBSCRIBE for more content on {video_topic} and related topics
👉 Hit the NOTIFICATION BELL to never miss an update
👉 SHARE this video with friends who might find it useful

Have questions? Drop them in the comments below! I read and respond to every comment."""

    def _generate_seo_section(self, video_title: str, video_topic: str) -> str:
        """Generate SEO keywords section."""
        keywords = [video_topic.lower()]

        # Add related keywords
        for category, words in self.keyword_data.get('trending_keywords', {}).items():
            if any(word in video_topic.lower() for word in words):
                keywords.extend(words)

        # Add high-value keywords
        keywords.extend(self.keyword_data.get('high_value_keywords', [])[:5])

        # Remove duplicates and limit
        unique_keywords = list(set(keywords))[:15]

        seo_section = "KEYWORDS: " + ", ".join(unique_keywords)
        return seo_section

    def _generate_additional_content(self, video_topic: str) -> str:
        """Generate additional content to meet minimum length requirements."""
        return f"""
ADDITIONAL RESOURCES:
For more information about {video_topic}, check out our related videos and playlists. We regularly update our content with the latest trends, tips, and best practices in the field.

DISCLAIMER:
This video is for educational purposes only. The information provided is based on current knowledge and best practices at the time of creation. Always consult with professionals for specific advice related to your situation."""

    def generate_optimized_tags(self, video_title: str, video_topic: str,
                              target_audience: str, script_content: str) -> List[str]:
        """Generate optimized tags for the video."""
        try:
            logger.info("Generating optimized tags")

            tags = set()

            # Add primary keywords from title
            title_words = video_title.lower().split()
            tags.update([word for word in title_words if len(word) > 2])

            # Add topic-related keywords
            topic_words = video_topic.lower().split()
            tags.update([word for word in topic_words if len(word) > 2])

            # Add audience-related tags
            audience_tags = [f"{target_audience.lower()} guide", f"{target_audience.lower()} tutorial"]
            tags.update(audience_tags)

            # Add high-value keywords
            high_value_tags = self.keyword_data.get('high_value_keywords', [])
            tags.update(high_value_tags[:10])

            # Add category-specific trending keywords
            for category, words in self.keyword_data.get('trending_keywords', {}).items():
                if category in video_topic.lower():
                    tags.update(words)

            # Extract keywords from script
            script_words = re.findall(r'\b[a-zA-Z]{4,}\b', script_content.lower())
            word_freq = Counter(script_words)
            common_script_words = [word for word, freq in word_freq.most_common(10) if freq > 3]
            tags.update(common_script_words)

            # Add YouTube-specific tags
            youtube_tags = self.keyword_data.get('youtube_tags', [])
            tags.update(youtube_tags[:5])

            # Create compound tags
            if len(video_title.split()) >= 2:
                compound_tag = ' '.join(video_title.split()[:3]).lower()
                tags.add(compound_tag)

            # Convert to list and limit
            tag_list = list(tags)[:self.seo_config['max_tags']]

            # Clean up tags
            cleaned_tags = []
            for tag in tag_list:
                tag = tag.strip()
                if len(tag) >= 2 and len(tag) <= 30:
                    cleaned_tags.append(tag)

            logger.info(f"Generated {len(cleaned_tags)} tags")
            return cleaned_tags

        except Exception as e:
            logger.error(f"Error generating tags: {e}")
            return [video_topic, 'tutorial', 'guide', 'educational']

    def generate_hashtags(self, video_title: str, video_topic: str) -> List[str]:
        """Generate optimized hashtags."""
        try:
            logger.info("Generating hashtags")

            hashtags = []

            # Primary hashtag (topic)
            primary_hashtag = re.sub(r'[^a-zA-Z0-9]', '', video_topic.replace(' ', ''))
            if primary_hashtag:
                hashtags.append(f"#{primary_hashtag}")

            # Title-based hashtags
            title_words = video_title.lower().split()
            for word in title_words[:3]:  # First 3 words
                if len(word) > 3:
                    hashtag = re.sub(r'[^a-zA-Z0-9]', '', word)
                    if hashtag:
                        hashtags.append(f"#{hashtag}")

            # Category hashtags
            category_hashtags = {
                'technology': ['#Technology', '#Tech', '#Innovation', '#Digital'],
                'education': ['#Education', '#Learning', '#Tutorial', '#Guide'],
                'business': ['#Business', '#Success', '#Growth', '#Strategy'],
                'default': ['#YouTube', '#Video', '#Content', '#Creator']
            }

            topic_lower = video_topic.lower()
            for category, tags in category_hashtags.items():
                if category in topic_lower:
                    hashtags.extend(tags[:3])
                    break
            else:
                hashtags.extend(category_hashtags['default'][:3])

            # Remove duplicates and limit
            unique_hashtags = list(set(hashtags))[:self.seo_config['hashtag_count']]

            logger.info(f"Generated {len(unique_hashtags)} hashtags")
            return unique_hashtags

        except Exception as e:
            logger.error(f"Error generating hashtags: {e}")
            return ['#YouTube', '#Tutorial', '#Educational']

    def generate_chapter_markers(self, script_content: str, video_duration: float) -> List[Dict]:
        """Generate chapter markers for the video."""
        try:
            logger.info("Generating chapter markers")

            # Split script into sections (simplified approach)
            sentences = script_content.split('.')
            total_sentences = len(sentences)

            # Target one chapter every self.seo_config['chapter_interval'] seconds
            chapter_interval = self.seo_config['chapter_interval']
            num_chapters = max(2, int(video_duration / chapter_interval))
            sentences_per_chapter = max(1, total_sentences // num_chapters)

            chapters = []
            current_time = 0.0

            for i in range(num_chapters):
                start_sentence = i * sentences_per_chapter
                end_sentence = min((i + 1) * sentences_per_chapter, total_sentences)

                chapter_sentences = sentences[start_sentence:end_sentence]
                chapter_text = '. '.join([s.strip() for s in chapter_sentences if s.strip()])

                # Generate chapter title from first sentence
                if chapter_text:
                    first_sentence = chapter_text.split('.')[0]
                    chapter_title = self._generate_chapter_title(first_sentence, i + 1)
                else:
                    chapter_title = f"Chapter {i + 1}"

                chapter = {
                    'chapter_number': i + 1,
                    'title': chapter_title,
                    'timestamp': self._format_timestamp(current_time),
                    'start_time': current_time,
                    'end_time': min(current_time + chapter_interval, video_duration),
                    'description': chapter_text[:100] + "..." if len(chapter_text) > 100 else chapter_text
                }

                chapters.append(chapter)
                current_time += chapter_interval

                if current_time >= video_duration:
                    break

            logger.info(f"Generated {len(chapters)} chapter markers")
            return chapters

        except Exception as e:
            logger.error(f"Error generating chapter markers: {e}")
            return []

    def _generate_chapter_title(self, first_sentence: str, chapter_num: int) -> str:
        """Generate a title for a chapter based on its content."""
        # Extract key phrases from the first sentence
        words = first_sentence.split()

        # Look for important keywords
        important_words = []
        for word in words:
            if len(word) > 4 and word.lower() not in ['this', 'that', 'with', 'from', 'they', 'have', 'will']:
                important_words.append(word)

        if important_words:
            title = f"Chapter {chapter_num}: {' '.join(important_words[:3]).title()}"
        else:
            title = f"Chapter {chapter_num}"

        # Limit title length
        if len(title) > 50:
            title = title[:47] + "..."

        return title

    def _format_timestamp(self, seconds: float) -> str:
        """Format seconds as HH:MM:SS timestamp."""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"

    def generate_end_screen_recommendations(self, video_topic: str) -> List[str]:
        """Generate end screen video recommendations."""
        try:
            logger.info("Generating end screen recommendations")

            # Mock recommendations (in production, would analyze your channel)
            recommendations = [
                f"Related: {video_topic} Advanced Tutorial",
                f"Beginner's Guide to {video_topic}",
                f"Top 10 Tips for {video_topic}",
                f"{video_topic} Best Practices",
                "Subscribe for More Content"
            ]

            logger.info(f"Generated {len(recommendations)} end screen recommendations")
            return recommendations

        except Exception as e:
            logger.error(f"Error generating end screen recommendations: {e}")
            return ["Subscribe for More Content", "Watch Next Video"]

    def analyze_seo_quality(self, title: str, description: str, tags: List[str],
                          video_topic: str) -> SEOAnalysis:
        """Analyze SEO quality of video metadata."""
        try:
            logger.info("Analyzing SEO quality")

            scores = {
                'title': self._analyze_title_seo(title, video_topic),
                'description': self._analyze_description_seo(description, video_topic),
                'tags': self._analyze_tags_seo(tags, video_topic)
            }

            # Calculate overall score
            overall_score = (scores['title'] * 0.4 + scores['description'] * 0.4 + scores['tags'] * 0.2)

            # Generate recommendations
            recommendations = self._generate_seo_recommendations(scores, title, description, tags)

            # Calculate keyword density
            keyword_density = self._calculate_keyword_density(title, description, video_topic)

            # Calculate readability score
            readability_score = self._calculate_readability_score(description)

            analysis = SEOAnalysis(
                title_score=scores['title'],
                description_score=scores['description'],
                tags_score=scores['tags'],
                overall_score=overall_score,
                recommendations=recommendations,
                keyword_density=keyword_density,
                readability_score=readability_score
            )

            logger.info(f"SEO analysis completed - Overall score: {overall_score:.1f}/100")
            return analysis

        except Exception as e:
            logger.error(f"Error analyzing SEO quality: {e}")
            return SEOAnalysis(50, 50, 50, 50, ["Analysis failed"], {}, 50)

    def _analyze_title_seo(self, title: str, video_topic: str) -> float:
        """Analyze title SEO score."""
        score = 0

        # Length check (optimal: 30-60 characters)
        if 30 <= len(title) <= 60:
            score += 25
        elif 20 <= len(title) <= 70:
            score += 15

        # Contains primary keyword
        if video_topic.lower() in title.lower():
            score += 25

        # Contains high-value keywords
        high_value_count = sum(1 for kw in self.keyword_data.get('high_value_keywords', [])
                             if kw.lower() in title.lower())
        score += min(high_value_count * 5, 20)

        # Numbers and special characters for CTR
        if any(char.isdigit() for char in title):
            score += 10
        if any(char in title for char in ['|', '-', ':', '●']):
            score += 10

        # Capitalization
        if title.istitle() or all(word.isupper() for word in title.split() if len(word) > 1):
            score += 10

        return min(score, 100)

    def _analyze_description_seo(self, description: str, video_topic: str) -> float:
        """Analyze description SEO score."""
        score = 0

        # Length check
        desc_length = len(description)
        if 1000 <= desc_length <= 3000:
            score += 25
        elif 500 <= desc_length <= 5000:
            score += 15

        # Contains primary keyword
        keyword_count = description.lower().count(video_topic.lower())
        if keyword_count >= 2:
            score += 20
        elif keyword_count >= 1:
            score += 10

        # Has chapters/timestamps
        if '0:00' in description or 'CHAPTER' in description.upper():
            score += 20

        # Has links
        if 'http' in description:
            score += 10

        # Has emojis (better engagement)
        if any(char in description for char in ['🔗', '👉', '•', '✅']):
            score += 10

        # Has call to action
        if 'subscribe' in description.lower() or 'comment' in description.lower():
            score += 15

        return min(score, 100)

    def _analyze_tags_seo(self, tags: List[str], video_topic: str) -> float:
        """Analyze tags SEO score."""
        score = 0

        # Tag count
        if 10 <= len(tags) <= 25:
            score += 30
        elif 5 <= len(tags) <= 30:
            score += 20

        # Contains primary keyword
        if any(video_topic.lower() in tag.lower() for tag in tags):
            score += 25

        # Contains high-value keywords
        high_value_count = sum(1 for kw in self.keyword_data.get('high_value_keywords', [])
                             for tag in tags if kw.lower() in tag.lower())
        score += min(high_value_count * 3, 20)

        # Tag length distribution
        good_length_tags = sum(1 for tag in tags if 5 <= len(tag) <= 25)
        if good_length_tags >= len(tags) * 0.7:
            score += 25

        return min(score, 100)

    def _generate_seo_recommendations(self, scores: Dict, title: str, description: str, tags: List[str]) -> List[str]:
        """Generate SEO recommendations based on analysis."""
        recommendations = []

        if scores['title'] < 70:
            if len(title) < 30:
                recommendations.append("Title is too short. Consider adding more descriptive keywords.")
            elif len(title) > 60:
                recommendations.append("Title is too long. Consider shortening for better display.")
            else:
                recommendations.append("Add high-value keywords like 'tutorial', 'guide', or 'complete' to your title.")

        if scores['description'] < 70:
            if len(description) < 1000:
                recommendations.append("Description is too short. Add more detail about what viewers will learn.")
            else:
                recommendations.append("Add chapter timestamps and more keywords to your description.")

        if scores['tags'] < 70:
            if len(tags) < 10:
                recommendations.append("Add more relevant tags to reach a wider audience.")
            else:
                recommendations.append("Ensure your tags include both broad and specific keywords.")

        return recommendations

    def _calculate_keyword_density(self, title: str, description: str, video_topic: str) -> Dict[str, float]:
        """Calculate keyword density for important terms."""
        text = (title + " " + description).lower()
        words = text.split()
        total_words = len(words)

        if total_words == 0:
            return {}

        # Calculate density for important keywords
        important_words = [video_topic.lower()] + self.keyword_data.get('high_value_keywords', [])[:5]
        density = {}

        for word in important_words:
            count = text.count(word)
            density[word] = (count / total_words) * 100

        return density

    def _calculate_readability_score(self, text: str) -> float:
        """Calculate readability score (simplified Flesch reading ease)."""
        sentences = text.split('.')
        words = text.split()

        if len(sentences) == 0 or len(words) == 0:
            return 50

        avg_sentence_length = len(words) / len(sentences)

        # Simplified readability score
        readability = max(0, min(100, 120 - (avg_sentence_length * 2)))

        return readability

    def optimize_seo_content(self, video_data: Dict) -> SEOContent:
        """Main method to optimize all SEO content for a video."""
        try:
            logger.info("Starting comprehensive SEO optimization")

            # Extract data from video_data
            video_title = video_data.get('videoTitle', '')
            video_topic = video_data.get('topic', '')
            script_content = video_data.get('generatedScript', '')
            target_audience = video_data.get('targetAudience', 'everyone')
            duration = video_data.get('duration', 0)
            duration_minutes = int(duration // 60) if duration else 20

            # Generate optimized components
            optimized_title = self.generate_ctr_optimized_title(
                video_title, video_topic, target_audience, duration_minutes
            )

            # Generate chapters first (needed for description)
            chapters = self.generate_chapter_markers(script_content, duration)

            optimized_description = self.generate_comprehensive_description(
                optimized_title, video_topic, script_content, chapters, target_audience
            )

            optimized_tags = self.generate_optimized_tags(
                optimized_title, video_topic, target_audience, script_content
            )

            optimized_hashtags = self.generate_hashtags(optimized_title, video_topic)

            end_screen_videos = self.generate_end_screen_recommendations(video_topic)

            # Create metadata
            metadata = {
                'optimized_at': time.strftime('%Y-%m-%d %H:%M:%S'),
                'video_length_minutes': duration_minutes,
                'target_audience': target_audience,
                'primary_keyword': video_topic,
                'optimization_version': '2.0'
            }

            # Analyze SEO quality
            analysis = self.analyze_seo_quality(
                optimized_title, optimized_description, optimized_tags, video_topic
            )
            metadata['seo_analysis'] = {
                'overall_score': analysis.overall_score,
                'title_score': analysis.title_score,
                'description_score': analysis.description_score,
                'tags_score': analysis.tags_score,
                'recommendations': analysis.recommendations
            }

            seo_content = SEOContent(
                title=optimized_title,
                description=optimized_description,
                tags=optimized_tags,
                hashtags=optimized_hashtags,
                chapters=chapters,
                end_screen_videos=end_screen_videos,
                metadata=metadata
            )

            logger.info(f"SEO optimization completed - Overall score: {analysis.overall_score:.1f}/100")
            return seo_content

        except Exception as e:
            logger.error(f"Error in SEO optimization: {e}")
            raise

def main():
    """Main function for testing the SEO optimizer."""
    try:
        optimizer = SEOOptimizer()

        # Test video data
        test_video_data = {
            'videoTitle': 'The Future of Artificial Intelligence',
            'topic': 'Artificial Intelligence',
            'generatedScript': 'Artificial intelligence is transforming how we work and live. This comprehensive guide covers the fundamentals of AI, machine learning, deep learning, and their practical applications in business, healthcare, and education. We will explore neural networks, natural language processing, computer vision, and the ethical considerations surrounding AI development.',
            'targetAudience': 'technology enthusiasts',
            'duration': 1800  # 30 minutes
        }

        # Optimize SEO content
        seo_content = optimizer.optimize_seo_content(test_video_data)

        print("=== SEO OPTIMIZATION RESULTS ===")
        print(f"\nTITLE ({len(seo_content.title)} chars):")
        print(seo_content.title)
        print(f"\nDESCRIPTION ({len(seo_content.description)} chars):")
        print(seo_content.description[:500] + "...")
        print(f"\nTAGS ({len(seo_content.tags)}):")
        print(", ".join(seo_content.tags))
        print(f"\nHASHTAGS ({len(seo_content.hashtags)}):")
        print(" ".join(seo_content.hashtags))
        print(f"\nCHAPTERS ({len(seo_content.chapters)}):")
        for chapter in seo_content.chapters[:3]:
            print(f"  {chapter['timestamp']} - {chapter['title']}")
        print(f"\nSEO SCORE: {seo_content.metadata['seo_analysis']['overall_score']:.1f}/100")

    except Exception as e:
        logger.error(f"Error in main: {e}")
        print(f"Error: {e}")

if __name__ == "__main__":
    main()