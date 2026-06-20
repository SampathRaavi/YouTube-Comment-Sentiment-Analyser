import json
import time
import os
from itertools import islice
from youtube_comment_downloader import YoutubeCommentDownloader, SORT_BY_POPULAR

# Configuration
video_url = "https://youtu.be/R704yP3dlXw?si=b_4sfgZak4QMTJYU"
output_file = "comments.json"
temp_file = "comments_temp.json"
max_comments = 20000  # Change this to fetch fewer comments for testing
batch_size = 100  # Save every 100 comments
delay_between_batches = 2  # Seconds - to avoid rate limiting

def load_existing_comments():
    """Load previously saved comments to resume from where we left off"""
    if os.path.exists(output_file):
        try:
            with open(output_file, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            return []
    return []

def save_comments(comments_list, is_temp=False):
    """Save comments to file"""
    file_to_save = temp_file if is_temp else output_file
    try:
        with open(file_to_save, "w", encoding="utf-8") as f:
            json.dump(comments_list, f, indent=2, ensure_ascii=False)
        return True
    except Exception as e:
        print(f"❌ Error saving to {file_to_save}: {e}")
        return False

def main():
    print(f"🚀 Starting comment scraper for: {video_url}")
    print(f"📊 Target: {max_comments} comments (will stop early if video has fewer)")
    print(f"💾 Auto-saving every {batch_size} comments with {delay_between_batches}s delays\n")
    
    # Check if we can resume
    existing_comments = load_existing_comments()
    if existing_comments:
        print(f"📂 Found {len(existing_comments)} existing comments. Resuming from where we left off...\n")
        comments_list = existing_comments
        start_index = len(existing_comments)
    else:
        comments_list = []
        start_index = 0
    
    try:
        downloader = YoutubeCommentDownloader()
        comments = downloader.get_comments_from_url(video_url, sort_by=SORT_BY_POPULAR)
        
        existing_keys = {(c.get('author'), c.get('text')) for c in comments_list}
        count = 0
        for comment in comments:
            key = (comment.get('author'), comment.get('text'))
            if key in existing_keys:
                continue
            
            count += 1
            filtered_comment = {
                "author": comment.get('author'),
                "text": comment.get('text')
            }
            comments_list.append(filtered_comment)
            existing_keys.add(key)
            
            # Print progress
            if count % 10 == 0:
                print(f"✓ Fetched {len(comments_list)} comments...")
            
            # Batch save and delay
            if count % batch_size == 0:
                print(f"  💾 Saving batch of {batch_size} comments ({len(comments_list)} total)...")
                if save_comments(comments_list):
                    print(f"  ✅ Saved successfully!")
                    print(f"  ⏳ Waiting {delay_between_batches}s before next batch (rate limiting)...")
                    time.sleep(delay_between_batches)
            
            # Stop if we reach max
            if count >= max_comments - start_index:
                break
        
        # Final save
        print(f"\n📝 Final save: {len(comments_list)} total comments...")
        if save_comments(comments_list):
            print(f"✅ All comments saved to: {output_file}")
            
            # Clean up temp file if it exists
            if os.path.exists(temp_file):
                os.remove(temp_file)
            
            # Print summary
            print(f"\n" + "="*50)
            print(f"📊 SUMMARY")
            print(f"="*50)
            print(f"Total comments scraped: {len(comments_list)}")
            print(f"File size: {os.path.getsize(output_file) / 1024 / 1024:.2f} MB")
            print(f"Output file: {output_file}")
            print(f"="*50)
        else:
            print(f"❌ Failed to save comments!")
    
    except Exception as e:
        print(f"\n❌ Error occurred: {e}")
        print(f"⚠️  Saving progress so far ({len(comments_list)} comments)...")
        if save_comments(comments_list):
            print(f"✅ Progress saved to: {output_file}")
            print(f"You can resume by running the script again!")

if __name__ == "__main__":
    main()
