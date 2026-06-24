
class BasePipeline:
    def __init__(self):
        self.entity_services = EntityServices()
        self.platform_services = PlatformServices()

    async def base_pipeline(self, level, organizationId, integrationId, start_date, end_date, platform_id):
        entity_details = await self.entity_services.get_all({"platformId": platform_id})
        
        platform = await self.platform_services.get_by_id(platform_id)
        platform_name = platform.get("name") if isinstance(platform, dict) else platform

        name_to_id_mapping = {
            entity.get("name"): entity["_id"]
            for entity in entity_details if "name" in entity and "_id" in entity
        }

        entity_id = name_to_id_mapping.get(level)

        if not entity_id:
            raise ValueError(f"Entity with name '{level}' not found.")

        match_stage = {
            '$match': {
                'entity': ObjectId(entity_id),
                'organizationId': ObjectId(organizationId),
                'platform': ObjectId(platform_id)
            }
        }

        pipeline = [match_stage]

        if integrationId:
            pipeline.append({
                '$match': {
                    'integrationId': {
                        '$in': [ObjectId(id) for id in integrationId]
                    }
                }
            })

        if platform_name == "Meta":
            date_field = "date_start"
        elif platform_name == "Google":
            date_field = "date"
        else:
            raise ValueError(f"Unsupported platform: {platform_name}")

        pipeline.append({
            '$lookup': {
                'from': 'insightsdata', 
                'let': {
                    'identifierId': '$_id'
                }, 
                'pipeline': [
                    {
                        '$match': {
                            '$expr': {
                                '$and': [
                                    {
                                        '$eq': [
                                            '$identifierId', '$$identifierId'
                                        ]
                                    }, {
                                        '$gte': [
                                            f'$insights.{date_field}', start_date  
                                        ]
                                    }, {
                                        '$lte': [
                                            f'$insights.{date_field}', end_date 
                                        ]
                                    }
                                ]
                            }
                        }
                    },
                    {
                        '$project': {
                            'insights': 1
                        }
                    }
                ], 
                'as': 'insights'
            }
        })

        pipeline.append({
            '$match': {'insights.0': {'$exists': True}}})

        pipeline.append({
            '$addFields': {
                'insights': '$insights.insights'
            }
        })


        return pipeline
    
    async def base_pipeline1(self, level, organizationId, integrationId, start_date, end_date, platform_id):
        entity_details = await self.entity_services.get_all({"platformId": platform_id})
        
        platform = await self.platform_services.get_by_id(platform_id)
        platform_name = platform.get("name") if isinstance(platform, dict) else platform

        name_to_id_mapping = {
            entity.get("name"): entity["_id"]
            for entity in entity_details if "name" in entity and "_id" in entity
        }

        entity_id = name_to_id_mapping.get(level)

        if not entity_id:
            raise ValueError(f"Entity with name '{level}' not found.")
        
        if platform_name == "Meta":
            date_field = "date_start"
        elif platform_name == "Google":
            date_field = "date"
        else:
            raise ValueError(f"Unsupported platform: {platform_name}")

        match_stage = {
            '$match': {
                'entity': ObjectId(entity_id),
                'organizationId': ObjectId(organizationId),
                'platform': ObjectId(platform_id),
                f'insights.{date_field}': { 
                    '$gte': start_date,
                    '$lte': end_date
                }
            }
        }

        pipeline = [match_stage]

        if integrationId:
            pipeline.append({
                '$match': {
                    'integrationId': {
                        '$in': [ObjectId(id) for id in integrationId]
                    }
                }
            })

        pipeline.append({
            '$lookup': {
                'from': 'entitydata',
                'let': {
                    'id': '$identifierId'
                },
                'pipeline': [
                    {
                        '$match': {
                            '$expr': {
                                '$eq': ['$_id', '$$id']
                            }
                        }
                    },
                    {
                        '$project': {
                            'name': 1,
                            'platform_data': 1,
                            '_id': 0
                        }
                    }
                ],
                'as': 'entity'
            }
        })

        pipeline.append({
            '$unwind': {
                'path': '$entity',
                'preserveNullAndEmptyArrays': True
            }
        })

        return pipeline
