from app.database.enums.assets_enums import AssetType,AssetSource
class DataUtils:
  
   
    def get_asset_id_from_ad_entity(self,platform_data):
        """
        Utility function to extract asset ID from an ad entity.
        """
        ad_type, video_ids, image_hashes = self.get_asset_type_and_id_from_ad_entity(platform_data)
        return  ad_type, video_ids, image_hashes
        
        
       
    def get_asset_type_and_id_from_ad_entity(self, platform_data):
        
        ad_type = None
        video_ids = []
        image_hashes = []



        asset_feed_spec = (
             platform_data.get("adcreatives", {})
             .get("data", [{}])[0]
             .get("asset_feed_spec")
        )

        object_story_spec = (
             platform_data
             .get("adcreatives", {})
             .get("data", [{}])[0]
             .get("object_story_spec")
        )

        image_hash = (
             platform_data.get("adcreatives", {})
             .get("data", [{}])[0]
             .get("image_hash")
        )

        video_ids = (
                platform_data.get("adcreatives", {})
                .get("data", [{}])[0]
                .get("video_id")
        )




        if asset_feed_spec and "videos" in asset_feed_spec:
            ad_type = AssetType.VIDEO.value

            #loop through videos and get video ids
            video_ids = [video.get("video_id") for video in asset_feed_spec.get("videos", []) if "video_id" in video]
            image_hashes = [video.get("thumbnail_hash") for video in asset_feed_spec.get("videos", []) if "thumbnail_hash" in video]

        elif asset_feed_spec and "images" in asset_feed_spec:
             ad_type = AssetType.IMAGE.value

             image_hashes = [image.get("hash") for image in asset_feed_spec.get("images", []) if "hash" in image]

        elif object_story_spec and "video_data" in object_story_spec:
             ad_type = AssetType.VIDEO.value

             video_ids = [object_story_spec.get("video_data", {}).get("video_id")]
             image_hashes = [object_story_spec.get("video_data", {}).get("image_hash")]

        elif object_story_spec and "image_hash" in object_story_spec:
             ad_type = AssetType.IMAGE.value
             image_hashes = [object_story_spec.get("image_hash")]

        elif object_story_spec and "link_data" in object_story_spec:
            child_attachments = object_story_spec.get("link_data", {}).get("child_attachments", [])
            image_hashes = [attachment.get("image_hash", {}) for attachment in child_attachments if "image_hash" in attachment]
            ad_type = AssetType.CAROUSEL.value if image_hashes else AssetType.IMAGE.value
        
        elif object_story_spec and "carousel_data" in object_story_spec:
             ad_type = AssetType.CAROUSEL.value 

             child_attachments = object_story_spec.get("carousel_data", {}).get("child_attachments", [])
             image_hashes = [attachment.get("image_data", {}).get("hash") for attachment in child_attachments if "image_data" in attachment]

        elif image_hash:
             ad_type = AssetType.IMAGE.value
             image_hashes = [image_hash]

        elif video_ids:
             ad_type = AssetType.VIDEO.value
             video_ids = [video_ids]


        return (ad_type, video_ids, image_hashes)
       
       
    def get_video_url_from_meta_response(self, video_data, asset_source):
          """
          Utility function to extract video URL from meta response based on asset source.
          """
          if asset_source == AssetSource.INSTAGRAM.value:
               return video_data.get("media_url")
          else:
               return video_data.get("source")
    def get_unique_effective_object_story_id(self, effective_object_story_id):
            """
            Utility function to extract unique effective object story ID from effective object story ID.
            """
            if effective_object_story_id:
               return effective_object_story_id.split("_")[0]
            return None
         